"""EXP-508: the existing champion gates, applied once to SAFETY slot 4 (moving averages 8/55).

    python scripts/exp508_gates.py register   write the specification (then commit and push it)
    python scripts/exp508_gates.py            run once

It reads the saved EXP-507 trades and payout figures. It picks no setting, runs no payout simulation, adds no trial and
cannot freeze a champion. The only new market replay is the existing random-direction gate, on slot 4's own frozen signals.
"""

import json
import math
import sys

import numpy as np
import yaml

from atom8n import validation
from atom8n.config import ROOT, data_dir, file_sha256, load_yaml
from atom8n.costs import CostModel
from atom8n.experiments import RESULTS, SPECS, pushed_commit
from atom8n.montecarlo import scaled
from atom8n.orchestrator import Research, git_head, now
from atom8n.strategies import LIBRARIES
from atom8n.vault import datasets, lineage, safety, trials
from atom8n.vault.lab import Lab, gates
from atom8n.vault.measure import Bench
from atom8n.vault.store import Events

EID, SID = "EXP-508", "moving_average_8_55"
HASH = "d5f77c9976043cc43a0c2039ffbcd466c202e2d4252211a43907424442eeb875"
LABEL = "SELECTION-AFFECTED EVALUATION ON PREVIOUSLY USED DATA. NOT INDEPENDENT VALIDATION AND NOT A CHAMPION PROMOTION"
SPEC, RESULT = SPECS / f"{EID}.yaml", RESULTS / f"{EID}.json"
CODE = ("vault/lab.py", "vault/measure.py", "vault/trials.py", "validation.py", "stats.py", "montecarlo.py", "costs.py", "kernel.py")


def inputs() -> dict:  # type: ignore[type-arg]
    p = load_yaml("protocol_v3.yaml")
    e = yaml.safe_load((SPECS / "EXP-507.yaml").read_text())
    return {
        "snapshot": {"id": SID, "sha256": HASH, "setting": safety.manifest(SID)["frozen_params"]},
        "trades": {"file": e["trades"]["file"], "sha256": e["trades"]["sha256"]},
        "payout_figures": {"file": "research/results/EXP-507.json", "sha256": file_sha256(RESULTS / "EXP-507.json")},
        "gate_code_sha256": {x: file_sha256(ROOT / "src/atom8n" / x) for x in CODE},
        "thresholds": {"file": "configs/protocol_v3.yaml", "sha256": file_sha256(ROOT / "configs/protocol_v3.yaml"), "statistical": p["gates"]["statistical"], "payout": p["gates"]["payout"],
                       "net_low_above": load_yaml("vault.yaml")["champions"]["net_low_above"]},
        "windows": {"evaluated": ["2017-01-03", "2022-12-30"], "used_to_select_8_55": ["2019-01-01", "2022-12-30"],
                    "2017-2018": "Historical evaluation data. Not independent: it is registered as development data and was used in rounds 1 to 3"},
        "trials_in_luck_tests": 440, "seed": p["seed"], "bootstrap": p["budget"]["bootstrap"], "random_benchmark": p["budget"]["random_benchmark"],
    }


def register() -> None:
    if SPEC.exists():
        raise SystemExit(f"{EID} is already registered")
    SPEC.write_text(yaml.safe_dump({
        "experiment": EID, "kind": "existing champion gates applied once to one preserved setting", "label": LABEL, "requested_by": "owner, 2026-12-22. The owner authorised the 2017-2022 window", **inputs(),
        "method": {
            "interval, profit factor, costs": "validation.metrics on the saved trades", "deflated Sharpe": "Lab.deflated at 440 trials, against the 338 stored return series", "family-wise SPA": "Lab.spa over the same family, with slot 4 added as a candidate",
            "random direction": "Lab.random_direction on slot 4's frozen signals, the same setting in every year", "regimes and years": "validation.regimes; volatility cut-offs come from 2013-2018 as the method requires",
            "neighbours": "read from the saved round 1 file; nothing is run", "payout gates": "read from EXP-507; nothing is simulated", "verdicts": "vault.lab.gates, unchanged"},
        "control": "The same calls must return the values already saved for all 81 earlier strategies, or the run stops",
        "trial_accounting": "Adds no trial. The written rule counts settings and logged looks (vault.trials.count); 8/55 is already counted. EXP-507 set a precedent of counting a look, so the owner is asked before any change",
        "decision": "None. Slot 4 is not promoted whatever the result. No ranking, criterion or snapshot changes", "data": {"used": ["nq_2013_2018", "nq_2019_2022"], "holdout_2023_2026": "sealed, not accessed", "EXP-401": "not touched"},
    }, sort_keys=False, width=110))
    print("registered; commit and push before running")


def run() -> None:
    spec, commit = yaml.safe_load(SPEC.read_text()), pushed_commit(SPEC)
    if RESULT.exists():
        raise SystemExit(f"{EID} has already run once")
    for k, x in json.loads(json.dumps(inputs())).items():
        if spec[k] != x:
            raise SystemExit(f"{k} differs from what was registered")
    if safety.verify(run=False)[SID]["digest"] != HASH or file_sha256(ROOT / spec["trades"]["file"]) != spec["trades"]["sha256"]:
        raise SystemExit("slot 4 or its trades are not what was locked")
    ev = Events()
    n = trials.count(ev)
    assert n == spec["trials_in_luck_tests"]
    R = Research(log=lambda *a: None, version=3)  # the loader refuses any file with sealed dates
    datasets.check_dates(ev, R.s.dates)
    lib = [st for v in LIBRARIES.values() for st in v]
    if not all((data_dir() / "cache" / f"{R.trial_id(st, p)}.npy").exists() for st in lib for p in st.configs()):
        raise SystemExit("a saved return series is missing; rebuilding it would be a new backtest")
    for d in spec["data"]["used"]:
        datasets.access(ev, d, EID, "existing gates on saved trades")
    rows = R.year_rows(2017, 2022)
    days = {str(d): i for i, d in enumerate(R.s.dates[rows])}
    wf = {}
    for name, x in json.loads((ROOT / "research/vault/daily_r.json").read_text()).items():  # saved, so no selection is rerun
        wf[name] = np.zeros(len(rows))
        for d, r in x.items():
            wf[name][days[d]] = r
    cfg = load_yaml("vault.yaml")
    pay = R.protocol["payout"]
    b = Bench(R.s, R.f, rows, R.train_rows, R.seed, R.ref, pay["horizon_days"], pay["block_days"], cfg["measure"])
    folds = {str(y): (np.zeros(0, int), R.year_rows(y, y)) for y in range(2017, 2023)}
    lab = Lab(R.s, R.f, b, folds, R.protocol, wf, np.column_stack([R.daily_r(R.trades(st, p), rows) for st in lib for p in st.configs()]))

    t = np.load(ROOT / spec["trades"]["file"])
    t = t[np.isin(t["row"], rows)]
    e507 = json.loads((RESULTS / "EXP-507.json").read_text())
    assert len(t) == e507["trades"]
    daily = b.daily_r(t)
    spa = lab.spa({SID: daily})
    known = json.loads((ROOT / "research/vault/population.json").read_text())["candidates"]
    off = [i for i, c in known.items() if abs(spa[i] - c["now"]["spa_p"]) > 0.002 or abs(lab.deflated(wf[i], c["now"]["trials"]) - c["now"]["deflated_sharpe"]) > 1e-4]
    if off:
        raise SystemExit(f"control failed: saved luck-test values do not come back for {off[:5]}")
    r = scaled(t, CostModel.load("baseline", "MNQ"), R.ref)["r"]
    m = {"history": validation.metrics(t, rows, "MNQ", R.ref, R.seed, spec["bootstrap"]), "regimes": validation.regimes(t, r, R.s, R.f, R.train_rows), "accounts": e507["accounts"],
         "robust": {"without_best_5pct": float(np.sort(r)[: len(r) - math.ceil(0.05 * len(r))].mean())}}
    grid = json.loads((ROOT / "reports/results/ma_trend.json").read_text())["robustness"]["grid_positive_share"]
    line = lineage.from_snapshot(SID, safety.SAFETY / SID)
    p_random = lab.random_direction(line, {y: {} for y in folds}, m["history"]["mean_r"])
    dsr = lab.deflated(daily, n)
    g = gates(m, R.protocol, dsr, spa[SID], grid, p_random, cfg["champions"]["net_low_above"])
    res = {"experiment": EID, "label": LABEL, "safety_id": SID, "snapshot_sha256": HASH, "at": now(), "spec_commit": commit, "run_commit": git_head(), "windows": spec["windows"], "trades": len(t), "trials": n,
           "control": f"{len(known)} of {len(known)} saved luck-test pairs came back", "sharpe_annual": m["history"]["sharpe_daily"], "history": m["history"], "regimes": m["regimes"], "gates": g,
           "all_met": {p: all(x["ok"] for x in v) for p, v in g.items()}, "eligible_for_blind_test": False, "promoted": False}
    with RESULT.open("x") as f:
        f.write(json.dumps(res, indent=1, default=float))
    with (ROOT / "research/verdicts.jsonl").open("a") as f:
        f.write(json.dumps({"experiment": EID, "strategy": SID, "status": "GATES EVALUATED, NO PROMOTION", "reasons": sorted({f"{p}: {x['name']} = {x['value']:.3f} (limit {x['limit']:g})" for p, v in g.items() for x in v if not x["ok"]}),
                            "at": res["at"], "spec_commit": commit, "run_commit": res["run_commit"], "final_params": spec["snapshot"]["setting"], "trials_counted": n, "eligible_for_blind_test": False}) + "\n")
    ev.add("GATES_EVALUATED", experiment=EID, id=SID, all_met=res["all_met"], trials=n, result_sha256=file_sha256(RESULT))
    assert trials.count(ev) == n
    safety.verify(run=False)
    print(json.dumps({k: res[k] for k in ("control", "sharpe_annual", "all_met", "trials")}, indent=1))
    for p, v in g.items():
        for x in v:
            print(f"{p:7}{'ok  ' if x['ok'] else 'FAIL'} {x['name']:46}{x['value']:10.4f}  {x['limit']:g}")
    print({k: v for k, v in m["regimes"].items()})


if __name__ == "__main__":
    register() if sys.argv[1:] == ["register"] else run()
