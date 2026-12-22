"""One-time: copy the owner's top three into SAFETY/ and lock them. Refuses to run once SAFETY/ is locked."""

import importlib.metadata as im
import json
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

from atom8n.config import ROOT, file_sha256
from atom8n.orchestrator import canonical_data_hash
from atom8n.rules import RuleSet
from atom8n.vault import snapshot as S

REF = sys.argv[1]  # commit whose code and results are being preserved
SAFETY = ROOT / "SAFETY"
if (SAFETY / "LOCK.json").exists():
    sys.exit("SAFETY is already locked")
E300 = json.loads((ROOT / "research/results/EXP-300.json").read_text())
Y = [str(y) for y in range(2017, 2023)]
DATA = ROOT / "data" / "sessions.npz"

THREE = {
    "trend_committee_original": dict(
        title="Trend committee", function="trend_vote", frozen={"votes": 5, "time": "9:30"}, experiment="EXP-300", round=2,
        result="reports/results_v2/trend_vote.json",
        entry="At 9:30 CT, compare price with five levels: the cash open, VWAP, the prior close, the 26-bar average of 15-minute bars and the 20-day average. If all five agree, buy or sell at the next bar's open.",
        exit="Stop 0.25 of the average daily range from the signal price. No target. Close at 14:59 CT.",
        weak=["Ten trades made 47% of its profit.", "It made only +0.03R a trade in 2013-2016, against +0.26R in 2017-2022.",
              "It was picked as the best of many trials on the same data.", "It trades on about one day in three, so results arrive slowly."]),
    "trend_committee_capped_2r": dict(
        title="Trend committee, capped winners", function="vote_bounded", frozen={"target_r": 2.0}, experiment="EXP-309", round=3,
        result="research/results/EXP-309.json",
        entry="Same entry as the trend committee: all five readings agree at 9:30 CT, enter at the next bar's open.",
        exit="Stop 0.25 of the average daily range. Target at twice the risk. Close at 14:59 CT.",
        weak=["The cap was added after seeing the original's results on the same data.", "Its published results used a 1.5R target in 2017 and 2R after. The frozen setting is 2R. Both are stored.",
              "It fails both luck tests.", "It is a version of the original, not a second discovery."]),
    "multi_horizon_original": dict(
        title="Multi-horizon sign agreement", function="multi_horizon", frozen={"time": "10:00", "stop_atr": 0.25}, experiment="EXP-300", round=1,
        result="reports/results/multi_horizon.json",
        entry="At 10:00 CT, check three signs: the overnight gap, the move since the cash open, and price against VWAP. If all three agree, enter that way at the next bar's open.",
        exit="Stop 0.25 of the average daily range. No target. Close at 14:59 CT.",
        weak=["It fails both luck tests.", "Its worst losing stretch was 20.7R, about $4,400 with one MNQ, against a $2,000 loss limit.",
              "It is also an intraday trend bet, so it tends to win and lose with the trend committee."]),
}


def account(p):  # type: ignore[no-untyped-def]
    out = {}
    for prod in ("direct", "pro"):
        x = p[f"{prod} | 1 MNQ"]
        b = x["baseline"]
        out[prod] = {"p_pass": b.get("p_pass"), "p_payout": b["p_payout"], "p_payout_ci_simulation_only": b["p_payout_ci"], "p_lost_before_payout": b["p_fail_before_payout"],
                     "net_per_attempt": b["expected_net"], "net_at_adverse_costs": x["adverse"]["expected_net"], "net_at_half_edge": x["half_edge"]["expected_net"],
                     "net_with_no_edge": x["no_edge"]["expected_net"], "median_days_to_payout": b["days_to_payout"]["median"]}
    return out


tmp = Path(tempfile.mkdtemp())
lock = {}
for sid, m in THREE.items():
    r = json.loads((ROOT / m["result"]).read_text())
    paths = E300["paths"][m["function"]] if m["experiment"] == "EXP-300" else r["payout"]
    assert r["final_params"] == m["frozen"], sid
    spec = {"id": sid, "function": m["function"], "frozen_params": m["frozen"], "schedule": {y: r["chosen_by_year"][y] for y in Y}, "contracts": 1, "root": "MNQ",
            "years": [2017, 2022], "reference_price": 28000.0, "seed": 20261223, "horizon_days": 750, "block_days": 5, "paths": 4000}
    d = tmp / sid
    S.write(d, REF, spec, {
        f"results/{Path(m['result']).name}": S.show(REF, m["result"]),
        "results/account_paths.json": json.dumps({"source": f"research/results/{m['experiment']}.json", "paths": paths}, indent=1).encode(),
        f"results/{m['experiment']}.yaml": S.show(REF, f"research/experiments/{m['experiment']}.yaml"),
        "requirements.txt": "".join(f"{k}=={im.version(k)}\n" for k in ("numpy", "scipy", "PyYAML")).encode()})
    got = S.reproduce(d, "--emit", "--data", str(DATA))
    # Before locking: the copy must rebuild the published account figures exactly.
    for prod in ("direct", "pro"):
        for sc in ("baseline", "adverse", "half_edge", "no_edge"):
            a, b = got["real"]["as_tested"]["account"][f"{prod} | {sc}"], paths[f"{prod} | 1 MNQ"][sc]
            for k, v in b.items():
                same = a[k] == v if not isinstance(v, float) else abs(a[k] - v) < 1e-9 * max(1, abs(v))
                assert same or isinstance(v, (list, dict)), (sid, prod, sc, k, a[k], v)
    assert len(got["real"]["as_tested"]["trades"]) == r["oos"]["trades"]
    (d / "expected").mkdir()
    (d / "expected/synthetic.json").write_text(json.dumps(got["synthetic"]))
    for k in ("as_tested", "frozen"):
        (d / f"expected/{k}.json").write_text(json.dumps(got["real"][k]))
    o, rb = r["oos"], r["robustness"]
    rules = {n: RuleSet.load(f) for n, f in (("pro", "lucidpro50k.yaml"), ("direct", "luciddirect50k.yaml"))}
    man = {
        "id": sid, "title": m["title"], "slot_reason": "docs/VAULT_PLAN.md", "status": "PRESERVED, NOT VALIDATED",
        "source_commit": REF, "function": m["function"], "frozen_params": m["frozen"], "tested_schedule": spec["schedule"], "entry": m["entry"], "exit": m["exit"],
        "sizing": "1 MNQ on every signal, one trade a day at most", "risk_controls": "The stop, the time exit and Lucid's own limits. No private daily stop in the published figures",
        "modules": S.closure(REF), "configs": list(S.CONFIGS), "costs": yaml.safe_load(S.show(REF, "configs/costs.yaml")), "commission_per_side_mnq": 0.50,
        "execution": "Market entry at the next bar's open. Stop before target inside one bar. Targets need a trade through. NQ prices stand in for MNQ",
        "experiment": m["experiment"], "round_found": m["round"], "original_verdict": r["status"],
        "data": {"id": canonical_data_hash(DATA), "file_sha256": file_sha256(DATA), "source": "Databento GLBX.MDP3 ohlcv-1m, NQ", "on_file": "2013-01-03 to 2022-12-30",
                 "scored": r["oos_dates"], "kind": "walk-forward on reused data. Not independent"},
        "account_rules": {n: {"name": x.raw["name"], "read_on": x.raw["retrieved"], "sha256": S.sha(S.show(REF, f"configs/{f}")), "unverified": x.unverified()}
                          for (n, x), f in zip(rules.items(), ("lucidpro50k.yaml", "luciddirect50k.yaml"))},
        "historical": {k: o[k] for k in ("trades", "mean_r", "ci95", "profit_factor", "win_rate", "sharpe_daily", "max_dd_r", "losing_streak", "median_stop_points", "worst_trade_r", "adverse_mean_r", "severe_mean_r")},
        "simulated_account": account(paths), "simulated_account_frozen_setting": account({f"{p} | 1 MNQ": {sc: got["real"]["frozen"]["account"][f"{p} | {sc}"] for sc in ("baseline", "adverse", "half_edge", "no_edge")} for p in ("direct", "pro")}),
        "account_drawdown": "Not recorded by the original experiment. See research/vault/population.json for the later analysis",
        "statistics": {"deflated_sharpe": rb["deflated_sharpe"], "spa_p": rb["spa_p"], "stages": r["stages"], "failed_gates": r["reasons"], "passed_gates": [g["name"] for g in r["gates"] if g["ok"]]},
        "known_weaknesses": m["weak"] + ["No independent test exists.", "MNQ fills are assumed. There is no MNQ data."],
        "python": sys.version.split()[0],
    }
    (d / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    a = man["simulated_account"]
    pc, usd = (lambda x: "n/a" if x is None else f"{100 * x:.0f}%"), (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}")
    (d / "README.md").write_text("\n".join([
        f"# {m['title']}", "", f"`{sid}` · **PROTECTED, NOT VALIDATED**", "", "Being here means it is preserved. It does not mean the edge is real.", "",
        "## Rules", "", f"- **Entry:** {m['entry']}", f"- **Exit:** {m['exit']}", "- **Size:** 1 MNQ, one trade a day at most.",
        f"- **Setting:** `{json.dumps(m['frozen'])}` for `{m['function']}`.", "",
        f"## Simulated results, {r['oos_dates'][0][:4]}-{r['oos_dates'][1][:4]}", "", "| | LucidPro 50K | LucidDirect 50K |", "|---|--:|--:|",
        *[f"| {n} | {f(a['pro'][k])} | {f(a['direct'][k])} |" for n, k, f in (
            ("Evaluation pass rate", "p_pass", pc), ("Reached a payout", "p_payout", pc), ("Lost before a payout", "p_lost_before_payout", pc), ("Average net per attempt", "net_per_attempt", usd),
            ("Net at higher costs", "net_at_adverse_costs", usd), ("Net at half the edge", "net_at_half_edge", usd), ("Net with no edge", "net_with_no_edge", usd))],
        "", f"History: {o['trades']} trades, {o['mean_r']:+.3f}R each (95% interval {o['ci95'][0]:+.2f} to {o['ci95'][1]:+.2f}), worst losing stretch {o['max_dd_r']:.1f}R.", "",
        "## Tests it fails", "", *[f"- {x}" for x in r["reasons"]], "", "## Known weaknesses", "", *[f"- {x}" for x in man["known_weaknesses"]], "",
        "## Reproduce", "", "```bash", f"python SAFETY/{sid}/reproduce.py                            # no market data needed", f"python SAFETY/{sid}/reproduce.py --data data/sessions.npz   # every trade and payout figure", "```", "",
        "It runs on the code in `src/` beside this file, never on the live package. Library versions are in `requirements.txt`. Everything else is in `MANIFEST.json`.", ""]))
    tree = S.files(d)
    lock[sid] = {"digest": S.digest(tree), "source_commit": REF, "experiment": m["experiment"], "files": tree}
    print(sid, lock[sid]["digest"][:16], len(tree), "files; published figures reproduced")
SAFETY.mkdir(exist_ok=True)
for sid in THREE:
    shutil.copytree(tmp / sid, SAFETY / sid, ignore=shutil.ignore_patterns("__pycache__"))
(SAFETY / "LOCK.json").write_text(json.dumps({"locked_on": "2026-12-22", "chosen_by": "owner, 2026-12-22. Slot 3 was confirmed by the owner because three ranking rules disagreed.", "snapshots": lock}, indent=1))
shutil.rmtree(tmp)
