"""EXP-507: one payout simulation for moving averages 8/55, from saved trades.

    python scripts/exp507_payout.py register   write the specification (then commit and push it)
    python scripts/exp507_payout.py            run once; refuses without a pushed specification or if a result exists

It never calls a strategy or a backtest. It cannot change SAFETY, the ranking rule or the active list.
"""

import hashlib
import json
import sys
from types import SimpleNamespace

import numpy as np
import yaml

from atom8n.config import ROOT, file_sha256, load_yaml
from atom8n.costs import CostModel
from atom8n.experiments import RESULTS, SPECS, pushed_commit
from atom8n.montecarlo import scaled
from atom8n.orchestrator import SIM_VERSION, git_head, now
from atom8n.strategies import REGISTRY
from atom8n.vault import datasets, safety, trials
from atom8n.vault.measure import Bench, account, rules_version
from atom8n.vault.store import Events

EID, RULE, PARAMS = "EXP-507", "ma_trend", {"fast": 8, "slow": 55, "stop_atr": 0.25}
SPEC, RESULT = SPECS / f"{EID}.yaml", RESULTS / f"{EID}.json"
LABEL = "RETROSPECTIVE SIMULATION ON PREVIOUSLY USED DATA. NOT INDEPENDENT VALIDATION"
ROW = [r for r in trials.rows() if r["strategy"] == RULE and r["params"] == PARAMS and r.get("sim_version") == SIM_VERSION][-1]
FILE = ROOT / "data" / "cache" / f"{ROW['id']}.npy"
MODULES = ("payout.py", "montecarlo.py", "stats.py", "costs.py", "rules.py", "instruments.py", "vault/measure.py")


def inputs() -> dict:  # type: ignore[type-arg]
    p3, v = load_yaml("protocol_v3.yaml"), load_yaml("vault.yaml")
    m = v["measure"]
    return {
        "trades": {"file": f"data/cache/{FILE.name}", "sha256": file_sha256(FILE), "saved_by_trial": ROW["id"], "note": "Local file. It derives from licensed data, so it is not on GitHub"},
        "setting": {"function": RULE, "params": PARAMS, "max_trades_per_day": REGISTRY[RULE].max_trades, "contracts": m["contracts"], "root": "MNQ"},
        "simulator": {"trade_version": SIM_VERSION, "modules_sha256": {x: file_sha256(ROOT / "src/atom8n" / x) for x in MODULES}},
        "account_rules": {p: rules_version(p) for p in ("pro", "direct")},
        "costs": {"file_sha256": file_sha256(ROOT / "configs/costs.yaml"), **{k: load_yaml("costs.yaml")[k] for k in ("baseline", "adverse")}, "commission_per_side_mnq": 0.50, "reference_index": p3["pricing"]["reference_price"],
                  "attempt_price": {"pro": 180, "direct": 515}, "resets": "none; every attempt is a new purchase"},
        "simulation": {"accounts": m["paths"], "history_draws": m["history_draws"], "accounts_per_history": m["paths_per_history"], "horizon_days": p3["payout"]["horizon_days"], "block_days": p3["payout"]["block_days"],
                       "seed": p3["seed"], "history_seed": p3["seed"] + 7},
        "scored_days": ["2017-01-03", "2022-12-30"],
    }


def register() -> None:
    if SPEC.exists():
        raise SystemExit(f"{EID} is already registered")
    SPEC.write_text(yaml.safe_dump({
        "experiment": EID, "kind": "one payout simulation from saved trades", "label": LABEL, "rule": RULE, "requested_by": "owner, 2026-12-22", "question": "What are the simulated payout odds of moving averages 8/55 exactly as proposed for SAFETY slot 3?",
        **inputs(), "scenarios": ["baseline", "adverse costs", "half the edge", "no edge"],
        "reported": ["evaluation pass rate", "payout probability", "net per attempt", "account-loss probability", "drawdown", "90% range from the trade history", "90% range from simulation error"],
        "compared_with": "multi_horizon as already saved in research/vault/population.json. It is not simulated again",
        "known_bias": "The setting was picked on 2019-2022, inside the scored period, and has the highest total of its eight settings",
        "decision": "None. No gate, ranking, eligibility or SAFETY slot changes, whatever the result", "trial_accounting": "Counts as one more look, although the setting was counted before",
        "data": {"used": ["nq_2013_2018", "nq_2019_2022"], "holdout_2023_2026": "sealed, not accessed", "EXP-401": "not executed"}}, sort_keys=False, width=110))
    print("registered; commit and push before running")


def run() -> None:
    spec, commit = yaml.safe_load(SPEC.read_text()), pushed_commit(SPEC)
    if RESULT.exists():
        raise SystemExit(f"{EID} has already run once")
    for k, x in json.loads(json.dumps(inputs())).items():
        if spec[k] != x:
            raise SystemExit(f"{k} differs from what was registered")
    safety.verify(run=False)
    ev = Events()
    for d in spec["data"]["used"]:
        datasets.access(ev, d, EID, "payout simulation from saved trades")
    z = np.load(ROOT / "data/sessions.npz")
    dates, ok = z["dates"], z["tradable"]
    datasets.check_dates(ev, dates)
    rows = np.flatnonzero(ok & (dates >= np.datetime64("2017-01-01")) & (dates <= np.datetime64("2022-12-31")))
    t = np.load(FILE)
    t = t[np.isin(t["row"], rows)]
    r = scaled(t, CostModel.load("baseline", "MNQ"), spec["costs"]["reference_index"])["r"]
    published = json.loads((ROOT / f"reports/results/{RULE}.json").read_text())["robustness"]["grid_total_r"][REGISTRY[RULE].configs().index(PARAMS)]
    assert abs(r.sum() - published) < 1e-6 and [str(dates[rows[0]]), str(dates[rows[-1]])] == spec["scored_days"]
    trials.add({"id": hashlib.sha256(EID.encode()).hexdigest()[:16], "strategy": "ma_trend_8_55_payout_look", "params": PARAMS, "experiment": EID, "parent": f"library:{RULE}", "root": RULE, "at": now(), "commit": git_head(),
                "note": LABEL.lower()})
    n = trials.mark(ev)
    s = spec["simulation"]
    # The bench needs no prices: only the scored days. Volatility sizing is off, as in every payout figure.
    b = Bench(None, SimpleNamespace(atr_pct=np.zeros(len(dates))), rows, rows, s["seed"], spec["costs"]["reference_index"], s["horizon_days"], s["block_days"], load_yaml("vault.yaml")["measure"])  # type: ignore[arg-type]
    tb = b.tables(t)
    res = {"experiment": EID, "label": LABEL, "rule": RULE, "params": PARAMS, "at": now(), "spec_commit": commit, "run_commit": git_head(), "trades": len(t), "trade_days": len(np.unique(t["row"])), "scored_days": len(rows),
           "mean_r": float(r.mean()), "trials_counted": n, "accounts": {p: account(b, tb, p) for p in ("pro", "direct")}, "eligible_for_blind_test": False}
    with RESULT.open("x") as f:
        f.write(json.dumps(res, indent=1, default=float))
    with (ROOT / "research/verdicts.jsonl").open("a") as f:
        f.write(json.dumps({"experiment": EID, "strategy": RULE, "status": "DESCRIPTIVE, NO VERDICT", "reasons": [LABEL], "at": res["at"], "spec_commit": commit, "run_commit": res["run_commit"], "final_params": PARAMS, "trials_counted": n,
                            "eligible_for_blind_test": False}) + "\n")
    ev.add("CALCULATION", experiment=EID, label=LABEL, spec_commit=commit, trades_sha256=spec["trades"]["sha256"], result_sha256=file_sha256(RESULT), trials=n)
    safety.verify(run=False)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    register() if sys.argv[1:] == ["register"] else run()
