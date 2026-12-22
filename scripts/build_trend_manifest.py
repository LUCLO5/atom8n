"""List every Trend Committee version on record, without choosing one. Reads saved results and trades already on record."""

import json
import subprocess

import numpy as np

from atom8n.config import ROOT, fingerprint
from atom8n.experiments import source_hash
from atom8n.strategies import REGISTRY
from atom8n.vault import forward, safety, trials
from atom8n.vault.lineage import live_digest
from atom8n.vault.measure import rules_version

OUT = ROOT / "research" / "prospective"
P = json.loads((ROOT / "research/vault/population.json").read_text())["candidates"]
lock = safety.lock()
head = subprocess.run(["git", "log", "-1", "--format=%H", "--", "src/atom8n/strategies/library3.py"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
common = {"execution": "Market entry at the next bar's open, stop before target inside a bar, targets need a trade through, flat by 14:59 CT",
          "costs": "MNQ $0.50 a side plus about 1 point of slippage a side at an index of 28,000. Assumed: there is no MNQ data", "size": "1 MNQ",
          "account_rules": {p: rules_version(p) for p in ("pro", "direct")}, "scored": "2017-01-03 to 2022-12-30, reused development data"}


def full(vid, fn, what, sid=None):  # type: ignore[no-untyped-def]
    c = P[fn]
    x = {"version": vid, "description": what, "function": fn, "setting": c["setting"], "settings_behind_the_results": c["schedule"], "protected": f"SAFETY/{sid}" if sid else None,
         "hash": lock[sid]["digest"] if sid else fingerprint([live_digest(), fn, c["setting"]]), "function_hash": source_hash(REGISTRY[fn]),
         "source_commit": lock[sid]["source_commit"] if sid else head, "experiment": c["experiment"], "historical": {k: c["history"][k] for k in ("trades", "mean_r", "ci95", "profit_factor", "sharpe_daily", "max_dd_r", "max_dd_dollars")},
         "accounts": {p: {k: a[k] for k in ("p_pass", "p_payout", "p_payout_90", "p_lost", "net", "net_90", "net_adverse", "net_half_edge", "drawdown", "days_to_payout")} for p, a in c["accounts"].items()},
         "gates_missed": {p: [f"{g['name']}: {g['value']:.3f}, needs {g['limit']:g}" for g in c["gates"][p] if not g["ok"]] for p in c["gates"]}, "trials_counted": c["now"]["trials"], **common}
    x["weaknesses"] = safety.manifest(sid)["known_weaknesses"] if sid else ["It fails the luck tests.", "No independent test exists.", "It is a variation of the original."]
    if sid:
        r = np.array([t[5] for t in json.loads((ROOT / "SAFETY" / sid / "expected/frozen.json").read_text())["trades"]])
        x["fixed_setting_all_years"] = {"trades": len(r), "mean_r": float(r.mean()), "accounts": safety.manifest(sid)["simulated_account_frozen_setting"]}
        x["trades_needed_to_confirm"] = {k: forward.trades_needed(r, z) for k, z in (("as_measured", 1.0), ("half_the_edge", 0.5), ("no_edge", 0.0))}
        x["trades_per_year"] = len(r) / 5.9
    return x


V = [
    full("TC-1 original", "trend_vote", "All five readings agree at 9:30 CT. No target", "trend_committee_original"),
    full("TC-2 capped winners", "vote_bounded", "Same entry. Profit target at 2R", "trend_committee_capped_2r"),
    full("TC-3 hourly", "vote_hourly", "Same vote at 9:30, 10:30, 11:30 and 12:30 CT, up to three trades a day. Target 1.5R"),
    full("TC-4 pre-market", "premarket_vote", "A similar vote at 7:00 CT. Rejected: it made almost nothing"),
]
known = {json.dumps([v["function"], v["setting"]], sort_keys=True) for v in V}
other = [{"function": r["strategy"], "setting": r["params"], "hash": fingerprint([live_digest(), r["strategy"], r["params"]]), "mean_r_2019_2022": r["validation"]["mean_r"], "trades_2019_2022": r["validation"]["trades"]}
         for r in {json.dumps([r["strategy"], r["params"]], sort_keys=True): r for r in trials.rows() if r["strategy"] in ("trend_vote", "vote_bounded", "vote_hourly", "premarket_vote")}.values()
         if json.dumps([r["strategy"], r["params"]], sort_keys=True) not in known]
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "trend_committee_manifest.json").write_text(json.dumps({"status": "READ-ONLY LIST. No version has been chosen", "all_results": "SIMULATED", "versions": V, "other_settings_tried": other}, indent=1, default=float))
usd, pc = (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}"), (lambda x: "n/a" if x is None else f"{100 * x:.0f}%")
L = ["# Trend Committee: every version on record", "", "**No version has been chosen, and none is validated.** All results are simulated, on 2017-2022 data that shaped the strategy. One MNQ per trade.", "",
     "| Version | Setting | Hash | Trades | Average trade |", "|---|---|---|--:|--:|", *[f"| **{v['version']}** | `{json.dumps(v['setting'])}` | `{v['hash'][:16]}` | {v['historical']['trades']} | {v['historical']['mean_r']:+.2f}R |" for v in V], "",
     "| Version | Account | Passes evaluation | Reaches payout | Lost first | Net per attempt (90% range) | Net, half edge |", "|---|---|--:|--:|--:|---|--:|"]
for v in V:
    for p, n in (("pro", "LucidPro"), ("direct", "LucidDirect")):
        a = v["accounts"][p]
        L.append(f"| {v['version']} | {n} | {pc(a['p_pass'])} | {pc(a['p_payout'])} | {pc(a['p_lost'])} | {usd(a['net'])} ({usd(a['net_90'][0])} to {usd(a['net_90'][1])}) | {usd(a['net_half_edge'])} |")
L += ["", "## How they differ", "", *[f"- **{v['version']}:** {v['description']}." for v in V], "", "TC-2's results used a 1.5R target in 2017 and 2R after. With 2R in every year it "
      f"averages {V[1]['fixed_setting_all_years']['mean_r']:+.2f}R, and nets {usd(V[1]['fixed_setting_all_years']['accounts']['pro']['net_per_attempt'])} on Pro and {usd(V[1]['fixed_setting_all_years']['accounts']['direct']['net_per_attempt'])} on Direct.", "",
      "## Gates missed", "", *[f"- **{v['version']}, {n}:** {'; '.join(v['gates_missed'][p])}." for v in V[:3] for p, n in (("pro", "LucidPro"), ("direct", "LucidDirect"))], "",
      "## Known weaknesses", "", *[f"- **{v['version']}:** {' '.join(v['weaknesses'])}" for v in V[:3]], "",
      "## Assumptions", "", f"- **Execution:** {common['execution']}.", f"- **Costs:** {common['costs']}.", f"- **Account rules:** {common['account_rules']['pro']}; {common['account_rules']['direct']}.", "",
      f"The JSON file beside this one has full hashes, commits and the {len(other)} other settings that were tried.", ""]
(OUT / "TREND_COMMITTEE.md").write_text("\n".join(L))
for v in V[:2]:
    print(v["version"], v["fixed_setting_all_years"]["mean_r"], v["trades_per_year"], v["trades_needed_to_confirm"])
