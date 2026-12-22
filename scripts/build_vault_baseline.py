"""One-time: register the datasets, count every past trial and rank the existing strategies from trades already on record.

No new setting is run. Each strategy's saved payout figures are recomputed and must match before anything is written.
"""

import json
import multiprocessing as mp
import sys

import numpy as np

from atom8n.config import ROOT, load_yaml
from atom8n.strategies import LIBRARIES, REGISTRY
from atom8n.vault import datasets as D
from atom8n.vault import trials
from atom8n.vault.lab import from_research
from atom8n.vault.measure import measure
from atom8n.vault.round import Vault, integrity, order, regate, save

v = Vault()
ev = v.ev()
if ev.of("RANKED"):
    sys.exit("the baseline already exists")
integrity(v, ROOT / "data" / "sessions.npz")
lab, R = from_research(v.cfg, v.challengers)
E300 = json.loads((ROOT / "research/results/EXP-300.json").read_text())["paths"]


def saved(name):  # type: ignore[no-untyped-def]
    for d in ("results", "results_v2"):
        p = ROOT / "reports" / d / f"{name}.json"
        if p.exists():
            return json.loads(p.read_text()), E300[name], "EXP-300", str(p.relative_to(ROOT))
    for p in (ROOT / "research/results").glob("EXP-*.json"):
        x = json.loads(p.read_text())
        if x.get("strategy") == name:
            return x, x["payout"], x["experiment"], str(p.relative_to(ROOT))
    raise FileNotFoundError(name)


def one(name):  # type: ignore[no-untyped-def]
    r, paths, exp, path = saved(name)
    t, chosen = R.walk_forward(REGISTRY[name])
    m = measure(lab.bench, t)
    for prod, a in m["accounts"].items():  # nothing already published may move
        assert abs(a["net"] - paths[f"{prod} | 1 MNQ"]["baseline"]["expected_net"]) < 1e-6, (name, prod)
    rb = r.get("robustness", {})
    rd = next(k for k, lib in LIBRARIES.items() if REGISTRY[name] in lib)
    return name, m | {"title": REGISTRY[name].title, "kind": "library", "root": name, "parent": None, "setting": r["final_params"], "schedule": r["chosen_by_year"], "experiment": exp, "round": f"ROUND-00{rd}",
                      "original": {"file": path, "status": r["status"], "failed_gates": r["reasons"], "deflated_sharpe": rb.get("deflated_sharpe"), "spa_p": rb.get("spa_p")},
                      "neighbours": rb.get("grid_positive_share", 0.0), "random_direction_p": rb.get("random_direction_p", 1.0)}, lab.bench.daily_r(t)


if __name__ == "__main__":
    with mp.get_context("fork").Pool(2) as p:
        got = list(p.imap(one, list(REGISTRY)))
    pop, daily = {n: m for n, m, _ in got}, {n: d for n, _, d in got}
    book = json.loads((ROOT / "research/results/EXP-312.json").read_text())
    src = {"provenance": "Databento GLBX.MDP3 ohlcv-1m, NQ.FUT, order GLBX-20261220-GWAL7SGEEV"}
    D.register(ev, "nq_2013_2018", D.DEVELOPMENT, "2013-01-01", "2018-12-31", False, used_by="rounds 1 to 3", influenced_selection=True, **src,
               note="Strategy ideas, 98 exploratory looks and settings were chosen here")
    D.register(ev, "nq_2019_2022", D.REUSED, "2019-01-01", "2022-12-31", False, used_by="rounds 1 to 3", influenced_selection=True, **src,
               note="Scored in every round. Together with 2017-2018 it decided which strategies looked best")
    D.register(ev, "nq_2023_2026", D.SEALED, "2023-01-01", "2026-12-18", True, influenced_selection=False, **src,
               note="Sealed and not in the research file. Yearly price level and daily range were seen once in a data check; no strategy result ever. See research/holdout_log.jsonl")
    D.register(ev, "nq_2010_2012", D.INDEPENDENT, "2010-06-06", "2012-12-31", True, influenced_selection=False, reserved_for="EXP-401", provenance="Databento GLBX.MDP3. Not bought",
               note="Reserved for the frozen EXP-401 test of trend_committee_capped_2r")
    D.register(ev, "nq_forward", D.FORWARD, "2026-12-23", None, True, influenced_selection=False, provenance="Days that have not happened yet", note="For strategies frozen before the first watched day")
    for rnd, why in (("ROUND-001", "23 strategies, 110 settings"), ("ROUND-002", "46 strategies, 183 settings, 98 exploratory looks"), ("ROUND-003", "12 strategies and one yearly book, 48 settings"),
                     ("AUDIT-2026-12-22", "SAFETY check and baseline ranking from trades on record")):
        for n in ("nq_2013_2018", "nq_2019_2022"):
            D.access(ev, n, rnd, why)
    D.check_dates(ev, lab.s.dates)
    n = trials.mark(ev)
    assert n == 439
    regate(pop, daily, lab, n, load_yaml("vault.yaml"))
    # The yearly book's accounts took simultaneous trades one after another, so it cannot be ranked fairly.
    never = {f"adaptive_book_{k}": "invalid" for k in book["results"]}
    table = order(v, ev, pop, daily, "ROUND-003", never)
    days = {str(d): i for i, d in enumerate(lab.s.dates[lab.bench.rows])}
    save(v, "ROUND-003", n, pop, table, daily, days, never)
    for prod in ("pro", "direct"):
        t = table[prod]
        print(prod, "eligible", t["eligible"], "active", t["active"], "dups", t["duplicates"])
        for i in t["order"]:
            a = pop[i]["accounts"][prod]
            print(f"  {i:22}{t['scores'][i]:6.1f} net {a['net']:7.0f} [{a['net_90'][0]:6.0f},{a['net_90'][1]:6.0f}] half {a['net_half_edge']:5.0f} gates {sum(g['ok'] for g in pop[i]['gates'][prod])}/{len(pop[i]['gates'][prod])} dsr {pop[i]['now']['deflated_sharpe']:.3f} spa {pop[i]['now']['spa_p']:.3f}")
    print(np.corrcoef(daily["trend_vote"], daily["multi_horizon"])[0, 1], np.corrcoef(daily["trend_vote"], daily["vote_bounded"])[0, 1], np.corrcoef(daily["trend_vote"], daily["ma_trend"])[0, 1], np.corrcoef(daily["trend_vote"], daily["vote_hourly"])[0, 1])
