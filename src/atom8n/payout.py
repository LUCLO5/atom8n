"""Official-rules account paths from purchase to payout, for LucidDirect and LucidPro.

Only Lucid's published rules live here. How many contracts to trade is a separate, labelled `Policy`.
Nothing in this file is an internal preference: no stall rule, no private daily stop, no contract cap below Lucid's.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from .instruments import INSTRUMENTS
from .montecarlo import DayTable
from .rules import RuleSet
from .stats import wilson

PRODUCTS = {"direct": "luciddirect50k.yaml", "pro": "lucidpro50k.yaml"}
TRADING_DAYS_PER_30 = 21


@dataclass(frozen=True)
class Policy:
    """A research choice, not a Lucid rule."""

    name: str
    contracts: int = 0  # fixed MNQ per trade
    risk_dollars: float = 0.0  # or: as many MNQ as fit this loss, at least one
    day_stop: float = float("inf")  # stop for the day after losing this much
    day_goal: float = float("inf")  # stop for the day after making this much

    def size(self, risk: np.ndarray, cost: np.ndarray, mult: float, cap: int) -> np.ndarray:
        if self.contracts:
            return np.where(np.isnan(risk), 0, min(self.contracts, cap))
        with np.errstate(invalid="ignore"):
            q = np.floor(self.risk_dollars / ((risk + cost) * mult))
        return np.where(np.isnan(risk), 0, np.clip(q, 1, cap))


def simulate(t: DayTable, idx: np.ndarray, rules: RuleSet, policy: Policy, root: str = "MNQ") -> dict[str, np.ndarray]:
    """Follow each path from purchase until it breaches, lapses, collects the last payout or runs out of days."""
    P, D = idx.shape
    R = {k: v["value"] for k, v in rules.raw["rules"].items()}
    mult, cap = INSTRUMENTS[root].multiplier, R["max_micros"] // INSTRUMENTS[root].micro_equiv
    s0, mll = rules.start, R["max_loss_limit"]
    base_dll = float(R["daily_loss_limit"]) if R["daily_loss_limit_enabled"] else np.inf
    has_eval = bool(rules.raw["has_evaluation"])
    goals, caps = np.array(R["payout_goals"], float), np.array(R["payout_caps"], float)
    funded = np.full(P, not has_eval)
    bal, peak, floor = np.full(P, s0), np.full(P, s0), np.full(P, s0 - mll)
    dll, scaled = np.full(P, base_dll), np.zeros(P, bool)
    live = np.ones(P, bool)
    breached, lapsed, done = np.zeros(P, bool), np.zeros(P, bool), np.zeros(P, bool)
    pass_day, first_pay, end_day = np.full(P, -1), np.full(P, -1), np.full(P, D)
    n_pay, cash = np.zeros(P, int), np.zeros(P)
    cyc, best, days_traded, last = np.zeros(P), np.zeros(P), np.zeros(P, int), np.full(P, -1)
    blocked = np.zeros(P, bool)
    top, out, dd = bal.copy(), np.zeros(P), np.zeros(P)  # highest equity, cash withdrawn and worst fall, per account
    for d in range(D):
        if not live.any():
            break
        i, start = idx[:, d], bal.copy()
        lock, traded, won = ~live, np.zeros(P, bool), np.zeros(P, bool)
        for k in range(t.risk.shape[1]):
            day = bal - start
            q = policy.size(t.risk[i, k], t.cost[i, k], mult, cap)
            q = np.where(lock | (day <= -policy.day_stop) | (day >= policy.day_goal), 0, q)
            go = q > 0
            if not go.any():
                continue
            pnl = np.where(go, np.nan_to_num(t.net[i, k]) * mult * q, 0.0)
            low = bal - (np.where(go, np.nan_to_num(t.mae[i, k]) * mult * q, 0.0) if R["mll_counts_unrealized"] else 0.0)
            dead = go & ((low <= floor) | (bal + pnl <= floor))
            dd = np.maximum(dd, np.where(go, top - np.maximum(np.minimum(low, bal + pnl), floor) - out, 0.0))
            seen = low if R["dll_counts_unrealized"] else bal + pnl
            hit = go & ~dead & (start - seen >= dll)
            pnl = np.where(hit, np.minimum(pnl, -(dll - (start - bal))), pnl)
            bal = np.where(dead, floor, bal + pnl)
            top = np.maximum(top, bal + out)
            breached |= dead
            traded |= go
            won |= go & ~dead & ~funded & (bal >= s0 + R.get("profit_target", np.inf))
            lock |= dead | hit | won
        gone = breached & live
        end_day[gone] = d + 1
        live &= ~breached
        last = np.where(traded, d, last)
        idle = live & (d - last >= TRADING_DAYS_PER_30)
        lapsed |= idle
        end_day[idle] = d + 1
        live &= ~idle
        # end of session: trail on the closing balance
        peak = np.where(live, np.maximum(peak, bal), peak)
        floor = np.where(live, np.maximum(floor, np.minimum(peak - mll, R["locked_floor"])), floor)
        up = live & (peak > R["initial_trail_balance"]) & np.isfinite(base_dll)
        dll = np.where(up, np.maximum(np.where(scaled, dll, 0.0), R["scaling_dll_fraction"] * (peak - s0)), dll)
        scaled |= up
        gain = np.where(live & funded, bal - start, 0.0)
        cyc, best = cyc + gain, np.maximum(best, gain)
        days_traded += traded & funded
        # payout request
        n = np.minimum(n_pay, len(goals) - 1)
        ask = live & funded & (cyc >= goals[n]) & (days_traded >= R["min_trading_days"])
        lim = R["consistency_funded"] * cyc
        ok = best < lim if R["consistency_strict"] else best <= lim + 1e-9
        room = bal - (R["payout_buffer_balance"] if R["payout_buffer_balance"] else floor)
        amt = np.minimum(caps[np.minimum(n_pay, len(caps) - 1)], room)
        ask &= amt >= R["payout_min_request"]
        blocked |= ask & ~ok
        pay = ask & ok
        bal = np.where(pay, bal - amt, bal)
        out += np.where(pay, amt, 0.0)
        cash += np.where(pay, amt * R["payout_split"], 0.0)
        first_pay = np.where(pay & (first_pay < 0), d + 1, first_pay)
        n_pay += pay
        cyc, best = np.where(pay, 0.0, cyc), np.where(pay, 0.0, best)
        days_traded = np.where(pay, 0, days_traded)
        full = pay & (n_pay >= R["max_payouts"])
        done |= full
        end_day[full] = d + 1
        live &= ~full
        # a passed evaluation becomes a fresh funded account the next session
        if won.any():
            pass_day = np.where(won, d + 1, pass_day)
            bal, peak = np.where(won, s0, bal), np.where(won, s0, peak)
            top = np.where(won, s0, top)
            floor = np.where(won, s0 - mll, floor)
            dll, scaled = np.where(won, base_dll, dll), scaled & ~won
            funded |= won
            cyc, best, days_traded = np.where(won, 0.0, cyc), np.where(won, 0.0, best), np.where(won, 0, days_traded)
    return dict(pass_day=pass_day, first_pay=first_pay, end_day=end_day, breached=breached, lapsed=lapsed, done=done, n_pay=n_pay,
                cash=cash, balance=bal, floor=floor, funded=funded, blocked=blocked, open=live, dd=dd)


def summary(r: dict[str, np.ndarray], rules: RuleSet) -> dict[str, Any]:
    P = len(r["cash"])
    paid = r["first_pay"] > 0
    fee = float(rules["purchase_price"])
    retry = float(rules["reset_price"] or fee)
    p = float(paid.mean())
    days = r["first_pay"][paid]
    dead = (r["breached"] | r["lapsed"]) & ~paid
    net = r["cash"] - fee
    out: dict[str, Any] = {
        "p_payout": p, "p_payout_ci": wilson(float(paid.sum()), P), "p_fail_before_payout": float(dead.mean()),
        "p_breach_before_payout": float((r["breached"] & ~paid).mean()), "p_open": float((~paid & ~dead).mean()),
        "p_consistency_delay": float(r["blocked"].mean()),
        "days_to_payout": {k: float(np.percentile(days, v)) if len(days) else None for k, v in dict(p10=10, median=50, p90=90).items()},
        "payouts_per_account": float(r["n_pay"].mean()), "mean_cash": float(r["cash"].mean()), "median_cash": float(np.median(r["cash"])),
        "expected_net": float(net.mean()), "expected_net_se": float(net.std() / np.sqrt(P)), "p_net_loss": float((net < 0).mean()),
        "drawdown": {k: float(np.percentile(r["dd"], v)) for k, v in dict(median=50, p90=90, p95=95).items()},
        "expected_fees_to_first_payout": fee + (1 / p - 1) * retry if p > 0 else None,
    }
    if rules.raw["has_evaluation"]:
        passed = r["pass_day"] > 0
        out |= {"p_pass": float(passed.mean()), "p_payout_given_pass": float(paid[passed].mean()) if passed.any() else None,
                "days_to_pass_median": float(np.median(r["pass_day"][passed])) if passed.any() else None}
    return out


def edge_scaled(t: DayTable, keep: float) -> DayTable:
    """Keep only a share of the measured gross edge. 0 is the no-edge control: same trades, same costs."""
    g = t.gross / t.risk
    return replace(t, net=t.net - (1 - keep) * float(np.nanmean(g)) * t.risk) if np.isfinite(g).any() else t
