"""Frozen validation gates. Nothing here may be tuned after results are seen."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from . import stats
from .costs import CostModel
from .data import Sessions
from .features import Features
from .montecarlo import scaled

PASS, FAIL, INSUFFICIENT, UNVERIFIED = "PASS", "FAIL", "INSUFFICIENT_DATA", "UNVERIFIED"


@dataclass
class Gate:
    name: str
    value: float | None
    limit: float
    ok: bool

    def text(self) -> str:
        v = "n/a" if self.value is None else f"{self.value:.3f}"
        return f"{self.name} = {v} (limit {self.limit:g})"


@dataclass
class Verdict:
    status: str
    gates: list[Gate] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


def gate(name: str, value: float | None, limit: float, op: str) -> Gate:
    v = value if value is not None and np.isfinite(value) else None
    ok = v is not None and {">": v > limit, ">=": v >= limit, "<=": v <= limit}[op]
    return Gate(name, None if value is None else float(value), limit, bool(ok))


def daily(trades: np.ndarray, r: np.ndarray, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sum of net R and trade count per day, with zeros on days without a trade."""
    pos = np.searchsorted(rows, trades["row"])
    n = len(rows)
    return np.bincount(pos, r, n).astype(float), np.bincount(pos, minlength=n)


def metrics(trades: np.ndarray, rows: np.ndarray, root: str, ref: float | None, seed: int, reps: int) -> dict[str, Any]:
    """Headline statistics in units of R (one unit of planned risk), after costs."""
    if not len(trades):
        return {"trades": 0}
    out: dict[str, Any] = {"trades": len(trades), "days": len(rows)}
    base = scaled(trades, CostModel.load("baseline", root), ref)
    d, n = daily(trades, base["r"], rows)
    boot = stats.bootstrap_mean_per_trade(d, n, np.random.default_rng(seed), reps)
    r = base["r"]
    out |= {
        "mean_r": float(r.mean()), "gross_mean_r": float((base["gross"] / base["risk"]).mean()),
        "ci95": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
        "ci90_low": float(np.percentile(boot, 5)),
        "profit_factor": stats.profit_factor(r), "win_rate": float((r > 0).mean()),
        "sharpe_daily": stats.sharpe(d), "t_stat": stats.t_stat(d),
        "max_dd_r": stats.max_drawdown(d), "total_r": float(d.sum()),
        "losing_streak": stats.losing_streak(r),
        "net_points_per_contract": float(base["net"].sum()),
        "net_dollars_per_mnq": float(base["net"].sum() * 2),
        "median_stop_points": float(np.median(base["risk"])),
        "worst_trade_r": float(r.min()),
    }
    for sc in ("adverse", "severe"):
        out[f"{sc}_mean_r"] = float(scaled(trades, CostModel.load(sc, root), ref)["r"].mean())
    out["original_price_mean_r"] = float(scaled(trades, CostModel.load("baseline", root), None)["r"].mean())
    return out


def regimes(trades: np.ndarray, r: np.ndarray, s: Sessions, f: Features, train_rows: np.ndarray) -> dict[str, Any]:
    """Volatility terciles use cut points from the training years only."""
    a = f.atr_pct
    lo, hi = np.nanpercentile(a[train_rows], [33.3, 66.7])
    row = trades["row"]
    trend = f.prev_close > f.daily_ma(50)
    masks = {
        "low_vol": a[row] < lo, "mid_vol": (a[row] >= lo) & (a[row] < hi), "high_vol": a[row] >= hi,
        "uptrend": trend[row], "downtrend": ~trend[row],
        "long": trades["side"] > 0, "short": trades["side"] < 0,
    }
    out: dict[str, Any] = {k: {"n": int(m.sum()), "mean_r": float(r[m].mean()) if m.any() else None} for k, m in masks.items()}
    yr = s.dates[row].astype("datetime64[Y]").astype(int) + 1970
    out["years"] = {int(y): {"n": int((yr == y).sum()), "mean_r": float(r[yr == y].mean()), "sum_r": float(r[yr == y].sum())}
                    for y in np.unique(yr)}
    # The shock week that broke many intraday systems, plus the worst tail of days by range
    big = (f.day_high - f.day_low) / f.prev_close
    cut = np.nanpercentile(big[train_rows], 99)
    m = big[row] > cut
    out["extreme_days"] = {"n": int(m.sum()), "mean_r": float(r[m].mean()) if m.any() else None,
                           "worst_r": float(r[m].min()) if m.any() else None}
    return out


def pre_holdout(m: dict[str, Any], reg: dict[str, Any], dsr: float, spa: float, neighbours: float, p_random: float,
                g: dict[str, float]) -> Verdict:
    if m["trades"] < g["min_trades"]:
        return Verdict(INSUFFICIENT, [], [f"only {m['trades']} out-of-sample trades, {g['min_trades']} required"])
    years = [y["sum_r"] for y in reg["years"].values()]
    worst = min(reg[k]["mean_r"] for k in ("low_vol", "mid_vol", "high_vol", "uptrend", "downtrend") if reg[k]["n"] >= 30)
    gates = [
        gate("OOS mean net R, 95% CI low", m["ci95"][0], g["mean_net_r_ci95_low_above"], ">"),
        gate("OOS profit factor", m["profit_factor"], g["profit_factor_min"], ">="),
        gate("OOS mean R at adverse costs", m["adverse_mean_r"], g["adverse_cost_mean_r_above"], ">"),
        gate("deflated Sharpe probability", dsr, g["deflated_sharpe_min"], ">="),
        gate("family-wise SPA p-value", spa, g["spa_p_max"], "<="),
        gate("share of positive years", float(np.mean([y > 0 for y in years])), g["positive_year_share_min"], ">="),
        gate("worst regime mean R", worst, g["worst_regime_mean_r_above"], ">"),
        gate("share of grid that is profitable", neighbours, g["neighbour_positive_share_min"], ">="),
        gate("random-direction p-value", p_random, g["random_direction_p_max"], "<="),
    ]
    bad = [x.text() for x in gates if not x.ok]
    return Verdict(FAIL if bad else "CLEARED", gates, bad)


def holdout(m: dict[str, Any], g: dict[str, float]) -> Verdict:
    if m["trades"] < g["min_trades"]:
        return Verdict(INSUFFICIENT, [], [f"only {m['trades']} holdout trades"])
    gates = [
        gate("holdout mean net R, 90% CI low", m["ci90_low"], g["mean_net_r_ci90_low_above"], ">"),
        gate("holdout profit factor", m["profit_factor"], g["profit_factor_min"], ">="),
        gate("holdout mean R at adverse costs", m["adverse_mean_r"], g["adverse_cost_mean_r_above"], ">"),
    ]
    bad = [x.text() for x in gates if not x.ok]
    return Verdict(FAIL if bad else "CLEARED", gates, bad)


def account(sim: dict[str, Any], g: dict[str, float]) -> Verdict:
    b, a, z = sim["baseline"]["evaluation"], sim["adverse"]["evaluation"], sim["no_edge"]["evaluation"]
    gates = [
        gate("P(pass evaluation)", b["p_pass"], g["pass_probability_min"], ">="),
        gate("P(fail or stall in evaluation)", b["p_fail_effective"], g["failure_probability_max"], "<="),
        gate("P(pass) at adverse costs", a["p_pass"], g["adverse_pass_probability_min"], ">="),
        gate("P(pass) above no-edge control", b["p_pass"] - z["p_pass"], g["pass_edge_over_no_edge_min"], ">="),
    ]
    bad = [x.text() for x in gates if not x.ok]
    return Verdict(FAIL if bad else "CLEARED", gates, bad)
