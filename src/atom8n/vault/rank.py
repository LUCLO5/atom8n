"""Eligibility, score, duplicates and the active top 10%. The rule is configs/vault.yaml and is fixed before a round."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

BLOCKING = {
    "insufficient_trades": "Insufficient trades", "insufficient_power": "Insufficient statistical power", "negative_economics": "Negative net payout economics",
    "cost_sensitive": "Excessive sensitivity to costs", "excessive_failure": "Excessive account failure probability", "excessive_drawdown": "Excessive drawdown",
    "poor_risk_adjusted": "Poor risk-adjusted performance", "invalid": "Invalid experiment",
}
OTHER = {
    "failed_statistics": "Failed statistical validation", "duplicate": "Duplicate or near-duplicate strategy", "outside_top": "Ranked below the active top 10%",
    "degraded": "Previously active, since degraded", "no_improvement": "No reliable improvement over its parent",
}
REASONS = BLOCKING | OTHER


def blocked(c: dict[str, Any], prod: str, e: dict[str, Any]) -> list[str]:
    if c.get("invalid"):
        return ["invalid"]
    h, r, a = c["history"], c.get("robust", {}), c.get("accounts", {}).get(prod)
    if h["trades"] < e["min_trades"] or a is None:
        return ["insufficient_trades"]
    tests = {
        "insufficient_power": r["effective_trades"] < e["min_effective_trades"], "negative_economics": a["net"] <= e["net_per_attempt_above"],
        "cost_sensitive": a["net_adverse"] <= e["net_at_adverse_costs_above"], "excessive_failure": a["p_lost"] > e["max_lost_before_payout"],
        "excessive_drawdown": h["max_dd_dollars"] > e["max_history_drawdown_dollars"], "poor_risk_adjusted": h["sharpe_daily"] < e["min_sharpe"],
    }
    return [k for k, bad in tests.items() if bad]


def features(c: dict[str, Any], prod: str) -> dict[str, float]:
    a, r, g = c["accounts"][prod], c["robust"], c["gates"]
    out = {
        "net_low": a["net_90"][0], "net_half_edge": a["net_half_edge"], "p_payout": a["p_payout"], "p_lost": -a["p_lost"], "net_adverse": a["net_adverse"],
        "without_best_trades": r["without_best_5pct"], "gates_passed": float(np.mean([x["ok"] for x in g[prod]])), "drawdown": -c["history"]["max_dd_dollars"],
        "worst_regime": r["worst_regime"] if r["worst_regime"] is not None else -9.0,
    }
    return out | ({"p_pass": a["p_pass"]} if a["p_pass"] is not None else {})


def scores(pop: dict[str, dict[str, Any]], ids: list[str], prod: str, weights: dict[str, float]) -> dict[str, float]:
    if not ids:
        return {}
    F = [features(pop[i], prod) for i in ids]
    keys = [k for k in weights if k in F[0]]
    total = sum(weights[k] for k in keys)
    out = np.zeros(len(ids))
    for k in keys:
        x = np.array([f[k] for f in F])
        pct = np.array([((x < v).sum() + 0.5 * (x == v).sum()) / len(x) for v in x])
        out += 100 * weights[k] / total * pct
    return dict(zip(ids, map(float, out)))


def rank(pop: dict[str, dict[str, Any]], corr: dict[str, dict[str, float]], prod: str, cfg: dict[str, Any], was_active: frozenset[str] = frozenset()) -> dict[str, Any]:
    e, R = cfg["eligibility"], cfg["ranking"]
    archived = {i: blocked(c, prod, e) for i, c in pop.items()}
    ok = [i for i in pop if not archived[i]]
    sc = scores(pop, ok, prod, R["weights"])
    order: list[str] = []
    twin: dict[str, str] = {}
    for i in sorted(ok, key=lambda k: (-sc[k], k)):
        like = next((k for k in order if corr[i][k] >= e["duplicate_correlation"]), None)
        if like:
            archived[i], twin[i] = ["duplicate"], like
        else:
            order.append(i)
    n = max(1, math.ceil(R["active_share"] * len(order) - 1e-9)) if order else 0
    active = order[:n]
    for i in order[n:]:
        archived[i] = ["outside_top"]
    for i in archived:
        if i not in active:
            if i in was_active:
                archived[i].append("degraded")
            if pop[i].get("gates") and not all(x["ok"] for x in pop[i]["gates"][prod]):
                archived[i].append("failed_statistics")
    return {"eligible": len(order), "order": order, "scores": sc, "active": active, "leaders": order[: R["leaders"]], "duplicates": twin,
            "archived": {i: v for i, v in archived.items() if i not in active},
            "related": [[a, b, round(corr[a][b], 2)] for k, a in enumerate(order[:10]) for b in order[k + 1 : 10] if corr[a][b] >= e["related_correlation"]]}


def correlations(daily: dict[str, np.ndarray]) -> dict[str, dict[str, float]]:
    ids = list(daily)
    m = np.column_stack([daily[i] for i in ids])
    with np.errstate(all="ignore"):
        c = np.nan_to_num(np.corrcoef(m, rowvar=False)) if len(ids) > 1 else np.ones((1, 1))
    return {a: {b: float(c[i, j]) for j, b in enumerate(ids)} for i, a in enumerate(ids)}
