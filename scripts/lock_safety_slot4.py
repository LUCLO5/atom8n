"""One-time: preserve moving averages 8/55, exactly as simulated in EXP-507, as SAFETY slot 4. Slots 1 to 3 are only read.

Any mismatch with EXP-507 stops before a file is written. The payout simulation is not repeated.
"""

import importlib.metadata as im
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

from atom8n.config import ROOT, file_sha256
from atom8n.vault import safety, trials
from atom8n.vault import snapshot as S
from atom8n.vault.store import Events

SID = "moving_average_8_55"
SAFETY, LOCK = safety.SAFETY, safety.SAFETY / "LOCK.json"
DATA = ROOT / "data" / "sessions.npz"
if (SAFETY / SID).exists():
    sys.exit("slot 4 is already locked")
old_bytes = LOCK.read_bytes()
old = json.loads(old_bytes)
safety.verify(run=False)

# ---- does everything point at one configuration? ------------------------------------------------------------
spec = yaml.safe_load((ROOT / "research/experiments/EXP-507.yaml").read_text())
res = json.loads((ROOT / "research/results/EXP-507.json").read_text())
REF, PARAMS = res["run_commit"], res["params"]
calc = [e for e in Events().of("CALCULATION") if e["experiment"] == "EXP-507"]
row = [r for r in trials.rows() if r["id"] == spec["trades"]["saved_by_trial"]]
ma = json.loads((ROOT / "reports/results/ma_trend.json").read_text())
saved = ROOT / spec["trades"]["file"]
CHECKS = {
    "one result on record, unchanged since it was written": len(calc) == 1 and file_sha256(ROOT / "research/results/EXP-507.json") == calc[0]["result_sha256"],
    "configuration": PARAMS == spec["setting"]["params"] == {"fast": 8, "slow": 55, "stop_atr": 0.25} and spec["rule"] == res["rule"] == "ma_trend",
    "source commit": REF == res["spec_commit"] == calc[0]["spec_commit"],
    "saved trades": file_sha256(saved) == spec["trades"]["sha256"] == calc[0]["trades_sha256"],
    "trades belong to this configuration": len(row) == 1 and row[0]["strategy"] == "ma_trend" and row[0]["params"] == PARAMS,
    "dependencies at that commit": all(S.sha(S.show(REF, f"src/atom8n/{m}")) == h for m, h in spec["simulator"]["modules_sha256"].items()),
    "costs at that commit": S.sha(S.show(REF, "configs/costs.yaml")) == spec["costs"]["file_sha256"],
    "account rules at that commit": all(spec["account_rules"][p].endswith(S.sha(S.show(REF, f"configs/{f}"))[:12]) for p, f in (("pro", "lucidpro50k.yaml"), ("direct", "luciddirect50k.yaml"))),
}
bad = [k for k, ok in CHECKS.items() if not ok]
if bad:
    sys.exit(f"STOP, ask the owner. Does not match EXP-507: {', '.join(bad)}")

m, sim = json.loads((ROOT / "reports/slot3_comparison.json").read_text())["trim"]["MA 8/55"], spec["simulation"]
strategy = {"id": SID, "function": "ma_trend", "frozen_params": PARAMS, "contracts": 1, "root": "MNQ", "years": [2017, 2022], "reference_price": float(spec["costs"]["reference_index"]),
            "seed": sim["seed"], "horizon_days": sim["horizon_days"], "block_days": sim["block_days"], "paths": sim["accounts"]}
tmp = Path(tempfile.mkdtemp())
d = tmp / SID
S.write(d, REF, strategy, {
    "src/atom8n/vault/__init__.py": S.show(REF, "src/atom8n/vault/__init__.py"), "src/atom8n/vault/measure.py": S.show(REF, "src/atom8n/vault/measure.py"), "configs/vault.yaml": S.show(REF, "configs/vault.yaml"),
    "results/EXP-507.json": (ROOT / "research/results/EXP-507.json").read_bytes(), "results/EXP-507.yaml": (ROOT / "research/experiments/EXP-507.yaml").read_bytes(), "results/EXP-507.md": (ROOT / "research/results/EXP-507.md").read_bytes(),
    "results/family_walk_forward_other_settings.json": (ROOT / "reports/results/ma_trend.json").read_bytes(), "results/slot3_comparison.json": (ROOT / "reports/slot3_comparison.json").read_bytes(),
    "requirements.txt": "".join(f"{k}=={im.version(k)}\n" for k in ("numpy", "scipy", "PyYAML")).encode()})
(d / "reproduce.py").write_bytes(Path(S.__file__).with_name("reproduce_507_template.py").read_bytes())

# ---- the preserved code must rebuild the saved trades exactly -----------------------------------------------
got = S.reproduce(d, "--emit", "--data", str(DATA), "--save-trades", str(tmp / "rebuilt.npy"))
a, b = np.load(saved), np.load(tmp / "rebuilt.npy")
if a.dtype != b.dtype or a.tobytes() != b.tobytes():
    sys.exit("STOP, ask the owner. The preserved code does not rebuild the saved trades exactly")
CHECKS["the preserved code rebuilds the saved trades exactly"] = True
assert len(got["frozen_trades"]) == res["trades"] == m["2017-2022"]["trades"]
(d / "expected").mkdir()
for k in ("synthetic", "frozen_trades"):
    (d / f"expected/{k}.json").write_text(json.dumps(got[k]))

LIMITS = [
    "The 8/55 setting was selected using 2019-2022 data, four of the six years it is scored on. No walk-forward year ever used it.",
    "It averaged +0.179R a trade in 2019-2022 and only +0.024R in 2017-2018, the years not used to select it.",
    f"Its average trade turns negative without its best 5% of trades: {m['2017-2022']['left_mean_r']:+.3f}R, against {m['2017-2022']['mean_r']:+.3f}R with them.",
    "Its standalone luck tests are unavailable: deflated Sharpe, family-wise and random-direction. They were never calculated for this setting alone.",
    "It has the highest 2017-2022 total of the eight settings tried, so its results are flattered.",
    "The history ranges do not correct for that selection.", "No independent test exists.", "MNQ fills are assumed. There is no MNQ data.",
]
acc = {p: {"p_pass": x["p_pass"], "p_payout": x["p_payout"], "p_lost_before_payout": x["p_lost"], "net_per_attempt": x["net"], "net_at_adverse_costs": x["net_adverse"], "net_at_half_edge": x["net_half_edge"],
           "net_with_no_edge": x["net_no_edge"], "median_days_to_payout": x["days_to_payout"]["median"],
           "history_range_90": {"p_pass": x["p_pass_90"], "p_payout": x["p_payout_90"], "p_lost": x["p_lost_90"], "net": x["net_90"], "average_drawdown": x["drawdown_mean_90"]},
           "simulation_error": x["sim_error"], "drawdown": x["drawdown"], "average_drawdown": x["drawdown_mean"]} for p, x in res["accounts"].items()}
ENTRY = "On completed 15-minute cash-session bars, trade when the 8-bar average crosses the 55-bar average, in the direction of the cross. Both averages carry over between days. Enter at the next bar's open. No signals after 14:15 CT, and at most two trades a day."
man = {
    "id": SID, "slot": 4, "title": "Moving-average trend 8/55", "status": "PRESERVED, NOT VALIDATED", "slot_reason": "Owner's preservation decision, 2026-12-22. Not a champion promotion and not a claim of independent validation",
    "source_commit": REF, "function": "ma_trend", "frozen_params": PARAMS, "entry": None, "exit": None, "sizing": "1 MNQ a trade, at most two trades a day", "risk_controls": "The stop, the strategy's exits and Lucid's own limits. No private daily stop",
    "modules": sorted([*S.closure(REF), "src/atom8n/vault/measure.py"]), "configs": [*S.CONFIGS, "vault.yaml"], "costs": spec["costs"], "execution": "Market entry at the next bar's open. Stop before target inside one bar. NQ prices stand in for MNQ",
    "experiment": "EXP-507", "round_found": 1, "original_verdict": "EXP-507 gave no verdict. The moving-average family failed its luck tests in round 1, with other settings",
    "matched_with_exp507": CHECKS, "saved_trades": spec["trades"] | {"note": "Local file. The first trial logged commit 178dcc9, which predates the simulator fix it ran with. This snapshot's code rebuilds the file byte for byte"},
    "data": {"source": "Databento GLBX.MDP3 ohlcv-1m, NQ", "on_file": "2013-01-03 to 2022-12-30", "scored": spec["scored_days"], "kind": "Retrospective simulation on previously used data. Not independent validation"},
    "account_rules": spec["account_rules"], "historical": {"trades": res["trades"], "mean_r": res["mean_r"], "without_best_5pct_mean_r": m["2017-2022"]["left_mean_r"], "by_period": m},
    "simulated_account": acc, "statistics": {"selected_using": "2019-01-01 to 2022-12-31", "standalone_luck_tests": "UNAVAILABLE", "deflated_sharpe": None, "spa_p": None, "random_direction_p": None, "gates": "Not evaluated for this setting"},
    "known_weaknesses": LIMITS, "python": sys.version.split()[0],
}
src = S.show(REF, "src/atom8n/strategies/library.py").decode()
fn = src[src.index("def ma_trend("):]
print(fn[: fn.index("\n\n\n")], file=sys.stderr)
man["entry"], man["exit"] = ENTRY, sys.argv[1] if len(sys.argv) > 1 else sys.exit("read the function printed above, then pass its exit rule in words")
(d / "MANIFEST.json").write_text(json.dumps(man, indent=1))
pc, usd = (lambda x: f"{100 * x:.1f}%"), (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}")
L = ["# Moving-average trend 8/55", "", f"`{SID}` · slot 4 · **PROTECTED, NOT VALIDATED**", "", "Preserved by the owner's choice. It is not a champion, and its edge is unproven.", "", "## Rules", "", f"- **Entry:** {man['entry']}", f"- **Exit:** {man['exit']}",
     f"- **Size:** {man['sizing']}.", f"- **Setting:** `{json.dumps(PARAMS)}` for `ma_trend`.", "", "## EXP-507: simulated on data already used", ""]
for p, n in (("pro", "LucidPro 50K"), ("direct", "LucidDirect 50K")):
    x = acc[p]
    h = x["history_range_90"]
    L += [f"**{n}**", "", "| | Result | 90% history range |", "|---|--:|--:|"]
    L += [f"| {k} | {f(x[q])} | {f(h[r][0])} to {f(h[r][1])} |" for k, q, r, f in (("Passes the evaluation", "p_pass", "p_pass", pc), ("Reaches a payout", "p_payout", "p_payout", pc), ("Lost before a payout", "p_lost_before_payout", "p_lost", pc),
                                                                                    ("Average net per attempt", "net_per_attempt", "net", usd), ("Average worst drawdown", "average_drawdown", "average_drawdown", usd)) if x[q] is not None] + [""]
L += ["Simulation error is in `results/EXP-507.md`.", "", "## Known limits", "", *[f"- {x}" for x in LIMITS], "", "## Reproduce", "", "```bash", f"python SAFETY/{SID}/reproduce.py                                      # no market data needed",
      f"python SAFETY/{SID}/reproduce.py --data data/sessions.npz             # every trade", f"python SAFETY/{SID}/reproduce.py --data data/sessions.npz --payout    # repeat EXP-507", "```", "",
      "EXP-507 was not repeated when this was locked. Its code, settings and trades were matched by hash instead.", "", "`results/family_walk_forward_other_settings.json` covers settings 8/34 and 13/34, not 8/55.", ""]
(d / "README.md").write_text("\n".join(L))
if not all(S.reproduce(d, "--data", str(DATA)).values()):
    sys.exit("STOP. The finished snapshot does not check out")

# ---- add slot 4; the first three entries are carried over untouched -----------------------------------------
tree = S.files(d)
new = {**old, "snapshots": {**old["snapshots"], SID: {"digest": S.digest(tree), "source_commit": REF, "experiment": "EXP-507", "files": tree}},
       "changes": [{"on": "2026-12-22", "by": "owner's instruction", "what": f"Added slot 4, {SID}. Slots 1 to 3 unchanged", "previous_lock_sha256": S.sha(old_bytes)}]}
assert {k: new["snapshots"][k] for k in old["snapshots"]} == old["snapshots"]
shutil.copytree(d, SAFETY / SID, ignore=shutil.ignore_patterns("__pycache__"))
LOCK.write_text(json.dumps(new, indent=1))
shutil.rmtree(tmp)
print(json.dumps({"matched": CHECKS, "digest": S.digest(tree), "files": len(tree), "lock_sha256": file_sha256(LOCK)}, indent=1))
