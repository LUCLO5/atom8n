"""Vectorised LucidPro account paths. tests/test_rules.py checks it against rules.Account."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from .costs import CostModel
from .instruments import INSTRUMENTS
from .rules import RuleSet
from .stats import stationary_index, wilson

# An account the risk manager will no longer trade is lost in practice even if Lucid has not closed it.
STALL_DAYS = 40


@dataclass
class DayTable:
    """Per-day trade slots in today's price terms. NaN risk marks an unused slot."""

    risk: np.ndarray  # (days, K) stop distance, points
    net: np.ndarray  # result after costs, points per contract
    mae: np.ndarray  # worst open loss, points, entry slippage included
    cost: np.ndarray
    vol: np.ndarray  # (days,) volatility multiplier for size
    gross: np.ndarray


def scaled(trades: np.ndarray, cost: CostModel, ref: float | None) -> dict[str, np.ndarray]:
    """Rescale to today's index level (ref) or keep original prices (ref=None), then charge costs."""
    k = ref / trades["entry"] if ref else np.ones(len(trades))
    px = trades["entry"] * k
    c = np.asarray(cost.round_trip_points(px, trades["slip_sides"]), float).reshape(-1)
    slip = np.asarray(cost.slip(px), float).reshape(-1)
    risk, gross = trades["risk"] * k, trades["gross"] * k
    return dict(risk=risk, gross=gross, cost=c, net=gross - c, mae=trades["mae"] * k + slip, r=(gross - c) / risk)


def day_table(trades: np.ndarray, rows: np.ndarray, cost: CostModel, ref: float | None, atr_pct: np.ndarray,
              vol_cfg: dict[str, Any]) -> DayTable:
    x = scaled(trades, cost, ref)
    pos = {int(r): i for i, r in enumerate(rows)}
    cnt = np.bincount([pos[int(r)] for r in trades["row"]], minlength=len(rows)) if len(trades) else np.zeros(len(rows), int)
    K = max(1, int(cnt.max(initial=0)))
    out = {f: np.full((len(rows), K), np.nan) for f in ("risk", "net", "mae", "cost", "gross")}
    fill = np.zeros(len(rows), int)
    for j, r in enumerate(trades["row"]):
        i = pos[int(r)]
        for f in out:
            out[f][i, fill[i]] = x[f][j]
        fill[i] += 1
    vol = np.ones(len(rows))
    if vol_cfg["enabled"]:
        with np.errstate(all="ignore"):
            vol = np.clip(vol_cfg["reference_atr_pct"] / atr_pct[rows], vol_cfg["floor"], 1.0)
        vol = np.where(np.isfinite(vol), vol, 1.0)
    return DayTable(vol=vol, **out)


def draw_days(n: int, horizon: int, block: float, paths: int, seed: int) -> np.ndarray:
    return stationary_index(n, horizon, block, np.random.default_rng(seed), paths)


def run_paths(t: DayTable, idx: np.ndarray, rules: RuleSet, risk: Any, root: str, phase: str = "evaluation",
              start_offset: float = 0.0) -> dict[str, np.ndarray]:
    P, D = idx.shape
    mult, cap = INSTRUMENTS[root].multiplier, risk.max_net_micros // INSTRUMENTS[root].micro_equiv
    s0 = rules.start
    bal = np.full(P, s0 + start_offset)
    peak = bal.copy()
    floor = np.full(P, s0 - rules["max_loss_limit"])
    dll_on = rules["daily_loss_limit_enabled"]
    dll = np.full(P, float(rules["daily_loss_limit"]) if dll_on else np.inf)
    scaled_dll = np.zeros(P, bool)
    alive = np.ones(P, bool)
    passed = np.zeros(P, bool)
    failed = np.zeros(P, bool)
    day_end = np.full(P, D)
    dll_hits = np.zeros(P, int)
    peak_eq, dd_intra, dd_eod = bal.copy(), np.zeros(P), np.zeros(P)
    streak, worst_streak = np.zeros(P, int), np.zeros(P, int)
    cyc_profit, cyc_max = np.zeros(P), np.zeros(P)
    paid, n_paid, first_pay = np.zeros(P), np.zeros(P, int), np.full(P, -1)
    target = s0 + rules["profit_target"]
    consistency_block = np.zeros(P, bool)
    last_trade, offered, taken = np.zeros(P, int), np.zeros(P, int), np.zeros(P, int)
    K = t.risk.shape[1]
    unreal = rules["mll_counts_unrealized"]
    for d in range(D):
        if not alive.any():
            break
        i = idx[:, d]
        start = bal.copy()
        lock = ~alive
        ntr, lossrun = np.zeros(P, int), np.zeros(P, int)
        for k in range(K):
            rk = t.risk[i, k]
            has = ~np.isnan(rk) & ~lock & alive
            if not has.any():
                break
            loss = start - bal
            has &= (bal - floor >= risk.min_buffer) & (loss < risk.max_daily_loss)
            has &= (ntr < risk.max_trades_per_session) & (lossrun < risk.max_consecutive_losses)
            room = np.minimum(risk.max_daily_loss - loss, dll - loss)
            bud = np.minimum(np.minimum(risk.max_risk_per_trade, risk.risk_fraction_of_buffer * (bal - floor)), room)
            with np.errstate(invalid="ignore"):
                q = np.floor(bud * t.vol[i] / ((rk + t.cost[i, k]) * mult))
            q = np.where(has, np.clip(np.nan_to_num(q), 0, cap), 0)
            go = q > 0
            offered += ~np.isnan(rk) & ~lock & alive
            taken += go
            last_trade = np.where(go, d + 1, last_trade)
            worst = np.where(go, np.nan_to_num(t.mae[i, k]) * mult * q, 0.0)
            pnl = np.where(go, np.nan_to_num(t.net[i, k]) * mult * q, 0.0)
            low = bal - (worst if unreal else 0.0)
            dead = go & ((low <= floor) | (bal + pnl <= floor))
            # daily loss limit: liquidated at the limit, then locked
            hit = go & ~dead & (start - low >= dll)
            pnl = np.where(hit, np.minimum(pnl, -(dll - (start - bal))), pnl)
            pnl = np.where(dead, floor - bal, pnl)
            peak_eq = np.maximum(peak_eq, bal)
            dd_intra = np.maximum(dd_intra, np.where(go, peak_eq - low, 0.0))
            bal = bal + pnl
            failed |= dead
            alive &= ~dead
            dll_hits += hit
            lock |= hit | dead
            ntr += go
            lossrun = np.where(go, np.where(pnl < 0, lossrun + 1, 0), lossrun)
            streak = np.where(go, np.where(pnl < 0, streak + 1, 0), streak)
            worst_streak = np.maximum(worst_streak, streak)
            if phase == "evaluation":
                win = alive & (bal >= target)
                passed |= win
                alive &= ~win
                lock |= win
        done_now = (~alive) & (day_end == D)
        day_end[done_now] = d + 1
        gain = np.where(alive, bal - start, 0.0)
        cyc_profit += gain
        cyc_max = np.maximum(cyc_max, gain)
        peak = np.where(alive, np.maximum(peak, bal), peak)
        dd_eod = np.maximum(dd_eod, np.where(alive | done_now, peak - bal, 0.0))
        floor = np.where(alive, np.maximum(floor, np.minimum(peak - rules["max_loss_limit"], rules["locked_floor"])), floor)
        if dll_on:
            sc = alive & (peak > rules["initial_trail_balance"])
            new = rules["scaling_dll_fraction"] * (peak - s0)
            dll = np.where(sc, np.maximum(np.where(scaled_dll, dll, 0.0), new), dll)
            scaled_dll |= sc
        if phase == "funded":
            caps = rules["payout_caps"]
            lim = np.array(caps, float)[np.minimum(n_paid, len(caps) - 1)] if caps else np.full(P, np.inf)
            amt = np.minimum(lim, bal - rules["payout_buffer_balance"])
            base = alive & (cyc_profit >= rules["payout_min_cycle_profit"]) & (amt >= rules["payout_min_request"])
            steady = cyc_max <= rules["consistency_funded"] * cyc_profit + 1e-9
            consistency_block |= base & ~steady
            pay = base & steady
            bal = np.where(pay, bal - amt, bal)
            paid += np.where(pay, amt, 0.0)
            first_pay = np.where(pay & (first_pay < 0), d + 1, first_pay)
            n_paid += pay
            cyc_profit, cyc_max = np.where(pay, 0.0, cyc_profit), np.where(pay, 0.0, cyc_max)
    return dict(passed=passed, failed=failed, days=day_end, dll_hits=dll_hits, dd_intra=dd_intra, dd_eod=dd_eod,
                streak=worst_streak, balance=bal, paid=paid, n_paid=n_paid, first_pay=first_pay,
                consistency_block=consistency_block, floor=floor, offered=offered, taken=taken,
                stalled=alive & ((bal - floor < risk.min_buffer) | (D - last_trade >= STALL_DAYS)))


def summarize(r: dict[str, np.ndarray], phase: str, rules: RuleSet) -> dict[str, Any]:
    P = len(r["passed"])
    q = lambda x, p: float(np.percentile(x, p)) if len(x) else None  # noqa: E731
    out: dict[str, Any] = {
        "paths": P,
        "p_fail": float(r["failed"].mean()), "p_fail_ci": wilson(r["failed"].sum(), P),
        "p_stalled": float(r["stalled"].mean()),
        "p_fail_effective": float((r["failed"] | r["stalled"]).mean()),
        "p_fail_effective_ci": wilson((r["failed"] | r["stalled"]).sum(), P),
        "share_of_signals_not_taken": float(1 - r["taken"].sum() / max(1, r["offered"].sum())),
        "p_daily_limit_hit": float((r["dll_hits"] > 0).mean()),
        "dd_intraday_median": q(r["dd_intra"], 50), "dd_intraday_p95": q(r["dd_intra"], 95),
        "dd_eod_median": q(r["dd_eod"], 50), "dd_eod_p95": q(r["dd_eod"], 95),
        "losing_streak_median": q(r["streak"], 50), "losing_streak_p95": q(r["streak"], 95),
    }
    if phase == "evaluation":
        d = r["days"][r["passed"]]
        p = float(r["passed"].mean())
        out |= {
            "p_pass": p, "p_pass_ci": wilson(r["passed"].sum(), P),
            "p_unresolved": float((~r["passed"] & ~r["failed"] & ~r["stalled"]).mean()),
            "days_to_pass": {k: q(d, v) for k, v in dict(p10=10, median=50, p90=90).items()},
            "mean_days_to_pass": float(d.mean()) if len(d) else None,
            "expected_attempts_per_pass": 1 / p if p else None,
        }
    else:
        first = r["first_pay"][r["first_pay"] > 0]
        out |= {
            "p_any_payout": float((r["n_paid"] > 0).mean()), "p_any_payout_ci": wilson(float((r["n_paid"] > 0).sum()), P),
            "median_days_to_first_payout": q(first, 50),
            "mean_trader_payout": float(r["paid"].mean() * rules["payout_split"]),
            "median_trader_payout": float(np.median(r["paid"]) * rules["payout_split"]),
            "p_consistency_delayed_payout": float(r["consistency_block"].mean()),
            "median_survival_days": q(r["days"], 50),
        }
    return out
