"""Stress one strategy's walk-forward trades. Diagnostics only: nothing here selects or changes a setting.

Usage: python scripts/deep_dive.py trend_vote
"""

import json
import sys
from dataclasses import replace

import numpy as np

from atom8n import stats
from atom8n.config import ROOT
from atom8n.costs import CostModel
from atom8n.kernel import simulate
from atom8n.montecarlo import day_table, draw_days, run_paths, scaled, summarize
from atom8n.orchestrator import Research
from atom8n.risk import RiskConfig
from atom8n.rules import RuleSet
from atom8n.strategies import LIBRARY, REGISTRY

name = sys.argv[1]
R = Research(log=lambda *a: None, version=2)
st = REGISTRY[name]
rows = R.year_rows(2017, 2022)
t, chosen = R.walk_forward(st)
cm = CostModel.load("baseline", "MNQ")
r = scaled(t, cm, R.ref)["r"]
d = R.daily_r(t, rows)
out: dict = {"strategy": name, "trades": len(t), "mean_r": float(r.mean()), "t_stat": stats.t_stat(d), "sharpe": stats.sharpe(d)}
s = np.sort(r)[::-1]
out["mean_r_without_best"] = {k: float(s[k:].mean()) for k in (5, 10, 20)}
out["share_of_profit_from_best_10"] = float(s[:10].sum() / r.sum())
out["latency_minutes"] = {}
for lag in (0, 1, 2, 5, 10):
    parts = []
    for y, p in chosen.items():
        g = st.generate(R.s, R.f, p)
        g = replace(g, intents=g.intents[np.isin(g.intents["row"], R.year_rows(y, y))])
        parts.append(scaled(simulate(R.s, g, st.max_trades, latency=lag), cm, R.ref)["r"])
    out["latency_minutes"][lag] = float(np.concatenate(parts).mean())
early = R.trades(st, chosen[2017])
early = early[np.isin(early["row"], R.year_rows(2013, 2016))]
out["2013_2016_in_sample_mean_r"] = float(scaled(early, cm, R.ref)["r"].mean())
corr = []
for o in LIBRARY:
    for p in o.configs():
        x = R.daily_r(R.trades(o, p), rows)
        both = (x != 0) & (d != 0)
        corr.append((float(np.corrcoef(x, d)[0, 1]), int(both.sum()), o.name, p))
corr.sort(key=lambda z: -z[0])
out["most_similar_v1"] = [{"correlation": c, "shared_days": n, "strategy": o, "params": p} for c, n, o, p in corr[:3]]
# A second, more lenient deflated Sharpe: trial spread as pure noise would produce it
sh = R.shared_tests()
z = np.sqrt(len(d))
v = 1 / z
hurdle = v * ((1 - stats.EULER) * stats.norm.ppf(1 - 1 / sh["n_trials"]) + stats.EULER * stats.norm.ppf(1 - 1 / (sh["n_trials"] * np.e)))
out["deflated_sharpe_registered"] = stats.deflated_sharpe(d, sh["trial_sharpes"], sh["n_trials"])
out["deflated_sharpe_if_trials_were_pure_noise"] = stats.probabilistic_sharpe(d, float(hurdle))
out["spa_p"] = sh["spa"][name]
# One MNQ on every signal
rules, base = RuleSet.load(), RiskConfig.load()
one = replace(base, max_risk_per_trade=1e9, risk_fraction_of_buffer=1.0, max_net_micros=1)
stop = scaled(t, cm, R.ref)["risk"] * 2
out["one_mnq_stop_dollars"] = {q: float(np.percentile(stop, q)) for q in (10, 50, 90, 100)}
out["one_mnq"] = {}
for h in (125, 250, 500):
    idx = draw_days(len(rows), h, 5, 4000, R.seed)
    for sc in ("baseline", "adverse", "severe", "no_edge"):
        tb = day_table(t, rows, CostModel.load("baseline" if sc == "no_edge" else sc, "MNQ"), R.ref, R.f.atr_pct, base.vol_scale)
        if sc == "no_edge":
            tb = replace(tb, net=tb.net - float(np.nanmean(tb.gross / tb.risk)) * tb.risk)
        e = summarize(run_paths(tb, idx, rules, one, "MNQ"), "evaluation", rules)
        out["one_mnq"][f"{h}d_{sc}"] = {k: e[k] for k in ("p_pass", "p_fail_effective", "p_unresolved", "days_to_pass")}
    # what if only half the measured edge is real
    tb = day_table(t, rows, cm, R.ref, R.f.atr_pct, base.vol_scale)
    e = summarize(run_paths(replace(tb, net=tb.net - 0.5 * float(np.nanmean(tb.gross / tb.risk)) * tb.risk), idx, rules, one, "MNQ"), "evaluation", rules)
    out["one_mnq"][f"{h}d_half_edge"] = {k: e[k] for k in ("p_pass", "p_fail_effective", "p_unresolved", "days_to_pass")}
p = ROOT / "reports" / "results_v2" / f"deep_dive_{name}.json"
p.write_text(json.dumps(out, indent=1, default=float))
print(json.dumps(out, indent=1, default=float))
