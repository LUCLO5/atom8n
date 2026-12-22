"""EXP-312: can any honest combination of everything built so far clear the evidence bar?

Each year, rank all strategies by their t-statistic over the previous four years, keep the top k with pairwise correlation under 0.5,
and trade them side by side at equal risk the next year.
"""

import json

import numpy as np

from atom8n import stats, validation
from atom8n.config import code_fingerprint
from atom8n.costs import CostModel
from atom8n.experiments import RESULTS, verify
from atom8n.montecarlo import scaled
from atom8n.orchestrator import SIM_VERSION, Research, git_head, now
from atom8n.round3 import payout_paths
from atom8n.strategies import LIBRARIES

spec, commit = verify("EXP-312")
assert not (RESULTS / "EXP-312.json").exists()
R = Research(log=lambda *a: None, version=3)
pool = [s for v in (1, 2, 3) for s in LIBRARIES[v]]
rows = R.year_rows(2017, 2022)
sh = R.shared_tests()
N = sh["n_trials"] + len(spec["parameters"]["k"])
out = {}
for k in spec["parameters"]["k"]:
    trades, picks = [], {}
    for y in range(2017, 2023):
        past, now_rows = R.year_rows(y - 4, y - 1)[:-1], R.year_rows(y, y)
        best = [(s, R.pick(s, y - 4, y - 1)) for s in pool]
        x = np.column_stack([R.daily_r(R.trades(s, p), past) for s, p in best])
        order = np.argsort([-stats.t_stat(x[:, i]) for i in range(len(best))])
        with np.errstate(all="ignore"):
            c = np.nan_to_num(np.corrcoef(x.T))
        keep: list[int] = []
        for i in order:
            if len(keep) < k and all(c[i, j] < 0.5 for j in keep):
                keep.append(int(i))
        picks[y] = [best[i][0].name for i in keep]
        for i in keep:
            t = R.trades(*best[i])
            trades.append(t[np.isin(t["row"], now_rows)])
    t = np.concatenate(trades)
    t = t[np.lexsort((t["in_slot"], t["row"]))]
    d = R.daily_r(t, rows)
    m = validation.metrics(t, rows, R.root, R.ref, R.seed, 2000)
    r = np.sort(scaled(t, CostModel.load("baseline", R.root), R.ref)["r"])
    yr = R.s.dates[rows].astype("datetime64[Y]").astype(int) + 1970
    out[str(k)] = {"picks": picks, "oos": m, "sharpe": stats.sharpe(d), "deflated_sharpe": stats.deflated_sharpe(d, sh["trial_sharpes"], N),
                   "mean_r_without_best_5pct": float(r[: int(0.95 * len(r))].mean()), "years": {int(a): float(d[yr == a].sum()) for a in np.unique(yr)},
                   "payout": payout_paths(R, t, rows)}
    R.trials.add({"id": f"EXP-312-k{k}", "sim_version": SIM_VERSION, "at": now(), "strategy": "adaptive_book", "params": {"k": k}, "data": R.data_hash,
                  "protocol": R.protocol_hash, "code": code_fingerprint(), "commit": git_head(), "oos_sharpe": out[str(k)]["sharpe"]})
best_k = max(out, key=lambda k: out[k]["sharpe"])
ok = out[best_k]["deflated_sharpe"] >= 0.95
res = {"experiment": "EXP-312", "strategy": "adaptive_book", "status": "FAIL" if not ok else "NEEDS_FULL_JUDGEMENT", "at": now(), "spec_commit": commit,
       "run_commit": git_head(), "trials_counted": N, "holdout": "sealed", "eligible_for_blind_test": False, "results": out,
       "reasons": [f"best Sharpe {out[best_k]['sharpe']:.2f}, deflated Sharpe probability {out[best_k]['deflated_sharpe']:.3f} (limit 0.95)"]}
(RESULTS / "EXP-312.json").write_text(json.dumps(res, indent=1, default=float))
R.verdicts.add({k: res[k] for k in ("experiment", "strategy", "status", "reasons", "at", "spec_commit", "run_commit", "trials_counted", "eligible_for_blind_test")})
for k, v in out.items():
    print(k, round(v["sharpe"], 2), round(v["deflated_sharpe"], 3), v["oos"]["trades"], round(v["oos"]["mean_r"], 3), v["years"], v["picks"][2022],
          {a: round(b["baseline"]["p_payout"], 2) for a, b in v["payout"].items()})
