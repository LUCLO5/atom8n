"""The bench a round runs on: development data, scored days, yearly folds and every earlier return series."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .. import stats, validation
from ..costs import CostModel
from ..data import Sessions
from ..features import Features
from ..kernel import simulate
from ..montecarlo import scaled
from ..strategies.base import Signals
from . import mutate
from .lineage import Line
from .measure import Bench


@dataclass
class Lab:
    s: Sessions
    f: Features
    bench: Bench
    folds: dict[str, tuple[np.ndarray, np.ndarray]]  # label -> (days settings are picked on, days they are scored on)
    protocol: dict[str, Any]
    walk_forwards: dict[str, np.ndarray]  # daily R per earlier strategy, for the family-wise test
    settings: np.ndarray  # daily R per earlier setting, days x settings
    data_id: str = ""
    data_path: Path | None = None
    later: dict[str, np.ndarray] = field(default_factory=dict)  # daily R of challenger settings, added as they run

    @property
    def matrix(self) -> np.ndarray:
        return np.column_stack([self.settings, *self.later.values()]) if self.later else self.settings

    def sharpes(self) -> np.ndarray:
        m = self.matrix
        sd = m.std(0, ddof=1)
        return np.divide(m.mean(0), sd, out=np.zeros(m.shape[1]), where=sd > 0)

    def deflated(self, daily: np.ndarray, trials: int) -> float:
        return stats.deflated_sharpe(daily, self.sharpes(), trials)

    def spa(self, new: dict[str, np.ndarray]) -> dict[str, float]:
        """Family-wise p-values over every series ever tried, with `new` added."""
        wf = {**self.walk_forwards, **new}
        m = np.column_stack([*wf.values(), self.matrix])
        p = stats.spa_test(m, np.random.default_rng(self.bench.seed), self.protocol["budget"]["bootstrap"])
        return dict(zip(wf, map(float, p)))

    # ---- one challenger ---------------------------------------------------------------------------------------
    def daily_all(self, t: np.ndarray, rows: np.ndarray) -> np.ndarray:
        t = t[np.isin(t["row"], rows)]
        return validation.daily(t, scaled(t, CostModel.load("baseline", "MNQ"), self.bench.ref)["r"], rows)[0] if len(t) else np.zeros(len(rows))

    def walk(self, line: Line, grid: list[dict[str, Any]], tried: list[np.ndarray]) -> tuple[np.ndarray, dict[str, dict[str, Any]], dict[str, Any]]:
        """Pick each fold's setting on earlier days only, by the same t-statistic rule as every earlier round."""
        chosen, parts = {}, []
        best = 0
        for label, (train, test) in self.folds.items():
            best = max(range(len(grid)), key=lambda i: stats.t_stat(self.daily_all(tried[i], train)))
            chosen[label] = grid[best]
            parts.append(tried[best][np.isin(tried[best]["row"], test)])
        last = np.unique(np.concatenate([self.folds[list(self.folds)[-1]][k] for k in (0, 1)]))
        final = max(range(len(grid)), key=lambda i: stats.t_stat(self.daily_all(tried[i], last)))
        return np.concatenate(parts), chosen, grid[final]

    def random_direction(self, line: Line, chosen: dict[str, dict[str, Any]], actual: float) -> float:
        rng, sims = np.random.default_rng(self.bench.seed), []
        base = line.signals(self.s, self.f)
        for label, c in chosen.items():
            sig = mutate.apply(base, self.s, self.f, c)
            sims.append(Signals(sig.intents[np.isin(sig.intents["row"], self.folds[label][1])], sig.exit_long, sig.exit_short))
        cm, reps, hits = CostModel.load("baseline", "MNQ"), self.protocol["budget"]["random_benchmark"], 0
        for _ in range(reps):
            r = [scaled(simulate(self.s, g, line.max_trades, flip=rng.choice([-1, 1], len(g.intents))), cm, self.bench.ref)["r"] for g in sims if len(g.intents)]
            hits += bool(np.concatenate(r).mean() >= actual) if r else 1
        return (hits + 1) / (reps + 1)


def gates(m: dict[str, Any], protocol: dict[str, Any], dsr: float, spa: float, neighbours: float, p_random: float, net_low_above: float) -> dict[str, list[dict[str, Any]]]:
    """Every protocol v3 gate, unchanged, for each account, plus one stricter gate on the honest payout interval."""
    g = protocol["gates"]
    out: dict[str, list[dict[str, Any]]] = {}
    if m["history"]["trades"] < g["statistical"]["min_trades"] or not m["accounts"]:
        few = {"name": "OOS trades", "value": m["history"]["trades"], "limit": g["statistical"]["min_trades"], "ok": False}
        return {"pro": [few], "direct": [few]}
    v = validation.pre_holdout(m["history"], m["regimes"], dsr, spa, neighbours, p_random, g["statistical"]).gates
    v.append(validation.gate("mean R without the best 5% of trades", m["robust"]["without_best_5pct"], g["statistical"]["mean_r_without_best_5pct_above"], ">"))
    p = g["payout"]
    for prod, a in m["accounts"].items():
        w = [
            validation.gate("P(payout)", a["p_payout"], p["p_payout_min"], ">="), validation.gate("P(account lost before payout)", a["p_lost"], p["p_fail_before_payout_max"], "<="),
            validation.gate("P(payout) at adverse costs", a["p_payout_adverse"], p["adverse_p_payout_min"], ">="),
            validation.gate("P(payout) above no-edge control", a["p_payout"] - a["p_payout_no_edge"], p["p_payout_over_no_edge_min"], ">="),
            validation.gate("expected net cash if half the edge is real", a["net_half_edge"], p["half_edge_expected_net_above"], ">"),
            validation.gate("net per attempt, 90% interval low", a["net_90"][0], net_low_above, ">"),
        ]
        out[prod] = [{"name": x.name, "value": x.value, "limit": x.limit, "ok": x.ok} for x in [*v, *w]]
    return out


def from_research(vault_cfg: dict[str, Any], challengers: Path) -> tuple[Lab, Any]:
    """The real development data. The loader itself refuses any file that contains sealed years."""
    from ..config import data_dir
    from ..orchestrator import Research

    R = Research(log=lambda *a: None, version=3)
    w = R.protocol["walk_forward"]
    rows = R.year_rows(w["first_test_year"], w["last_test_year"])
    pay = R.protocol["payout"]
    b = Bench(R.s, R.f, rows, R.train_rows, R.seed, R.ref, pay["horizon_days"], pay["block_days"], vault_cfg["measure"])
    folds = {str(y): (R.year_rows(y - w["train_years"], y - 1)[: -int(R.protocol["purge_days"])], R.year_rows(y, y)) for y in range(w["first_test_year"], w["last_test_year"] + 1)}
    lib = [*R.earlier, *R.library]
    lab = Lab(R.s, R.f, b, folds, R.protocol, {st.name: R.daily_r(R.walk_forward(st)[0], rows) for st in lib},
              np.column_stack([R.daily_r(R.trades(st, p), rows) for st in lib for p in st.configs()]), R.data_hash, data_dir() / "sessions.npz")
    dates = {str(d): i for i, d in enumerate(R.s.dates[rows])}
    for p in sorted(challengers.glob("*/result.json")):
        x = json.loads(p.read_text())
        for i, z in enumerate(x["daily_r"]):
            v = np.zeros(len(rows))
            for d, r in z.items():
                v[dates[d]] = r
            lab.later[f"{p.parent.name}#{i}"] = v
    return lab, R


__all__ = ["Lab", "from_research", "gates"]
