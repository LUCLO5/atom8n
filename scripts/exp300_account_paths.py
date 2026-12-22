"""EXP-300: payout odds of all earlier strategies under Lucid's rules, and how strong an edge would need to be."""

import json
import multiprocessing as mp
from statistics import NormalDist

import numpy as np

from atom8n import stats
from atom8n.experiments import RESULTS, verify
from atom8n.orchestrator import Research, git_head, now
from atom8n.payout import PRODUCTS, edge_scaled, simulate, summary
from atom8n.round3 import NO_VOL, POLICIES, payout_paths
from atom8n.rules import RuleSet
from atom8n.strategies import LIBRARIES, REGISTRY

_, commit = verify("EXP-300")
R = Research(log=lambda *a: None, version=3)
rows = R.year_rows(2017, 2022)
names = [s.name for v in (1, 2) for s in LIBRARIES[v]]


def one(n):  # type: ignore[no-untyped-def]
    return n, payout_paths(R, R.walk_forward(REGISTRY[n])[0], rows)


if __name__ == "__main__":
    with mp.get_context("fork").Pool(2) as p:
        paths = dict(p.imap(one, names))
    from atom8n.costs import CostModel
    from atom8n.montecarlo import day_table, draw_days

    t = R.walk_forward(REGISTRY["trend_vote"])[0]
    tb = day_table(t, rows, CostModel.load("baseline", "MNQ"), R.ref, R.f.atr_pct, NO_VOL)
    idx = draw_days(len(rows), 750, 5, 4000, R.seed)
    frontier = {str(k): {f"{pr} | {q}": summary(simulate(edge_scaled(tb, k), idx, RuleSet.load(c), POLICIES[q]), RuleSet.load(c))["p_payout"]
                         for pr, c in PRODUCTS.items() for q in POLICIES} for k in (0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2)}
    sh = R.shared_tests()
    n, N = len(rows), sh["n_trials"]
    v = float(np.std(sh["trial_sharpes"], ddof=1))
    z = NormalDist().inv_cdf
    hurdle = v * ((1 - stats.EULER) * z(1 - 1 / N) + stats.EULER * z(1 - 1 / (N * np.e)))
    need = hurdle + z(0.95) / np.sqrt(n - 1)
    noise = 1 / np.sqrt(n) * ((1 - stats.EULER) * z(1 - 1 / N) + stats.EULER * z(1 - 1 / (N * np.e)))
    out = {"experiment": "EXP-300", "at": now(), "spec_commit": commit, "run_commit": git_head(), "holdout": "sealed", "eligible_for_blind_test": False,
           "paths": paths, "edge_multiple_trend_vote": frontier,
           "annual_sharpe": {"trend_vote": stats.sharpe(R.daily_r(t, rows)), "expected_best_of_all_trials": hurdle * 252**0.5,
                             "needed_to_clear_deflated_sharpe": need * 252**0.5, "expected_best_if_all_trials_were_noise": noise * 252**0.5},
           "trials_counted": N, "days": n}
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "EXP-300.json").write_text(json.dumps(out, indent=1, default=float))
