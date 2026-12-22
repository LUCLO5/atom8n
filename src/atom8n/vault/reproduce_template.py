"""Rebuild this snapshot's results with the code and settings stored beside this file.

    python reproduce.py                          synthetic check, no market data needed
    python reproduce.py --data data/sessions.npz every trade and every payout figure

The last line printed is JSON. Exit code 0 means everything matched.
"""

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.pop("ATOM8N_CONFIG_DIR", None)
sys.path.insert(0, str(HERE / "src"))

import numpy as np  # noqa: E402

import atom8n  # noqa: E402

assert atom8n.__file__ and Path(atom8n.__file__).is_relative_to(HERE), "wrong package on the path"
from atom8n import data, payout  # noqa: E402
from atom8n.costs import CostModel  # noqa: E402
from atom8n.features import Features  # noqa: E402
from atom8n.kernel import simulate  # noqa: E402
from atom8n.montecarlo import day_table, draw_days, scaled  # noqa: E402
from atom8n.rules import RuleSet  # noqa: E402
from atom8n.strategies import REGISTRY  # noqa: E402

SPEC = json.loads((HERE / "strategy.json").read_text())
ST = REGISTRY[SPEC["function"]]
NUM = ("side", "in_slot", "out_slot", "entry", "exit", "risk", "gross", "mae")


def trades(s, f, p):
    if "base_params" not in SPEC:
        return simulate(s, ST.generate(s, f, p), ST.max_trades)
    from atom8n.vault import mutate  # a descendant: the base strategy, then each recorded change in order

    sig = ST.generate(s, f, SPEC["base_params"])
    for step in [*SPEC["chain"], p]:
        sig = mutate.apply(sig, s, f, step)
    return simulate(s, sig, ST.max_trades)


def synthetic():
    s = data.synthetic(210, seed=21)
    t = trades(s, Features(s), SPEC["frozen_params"])
    return [[int(x["row"]), *(float(x[k]) for k in NUM)] for x in t]


def real(path):
    s = data.Sessions.load(Path(path))
    f = Features(s)
    a, b = SPEC["years"]
    rows = s.between(f"{a}-01-01", f"{b}-12-31")
    rows = rows[s.tradable[rows]]
    yr = s.dates.astype("datetime64[Y]").astype(int) + 1970
    out = {}
    for name, sched in (("as_tested", SPEC["schedule"]), ("frozen", {y: SPEC["frozen_params"] for y in SPEC["schedule"]})):
        parts = []
        for y, p in sched.items():
            t = trades(s, f, p)
            parts.append(t[np.isin(t["row"], rows) & (yr[t["row"]] == int(y))])
        t = np.concatenate(parts)
        r = scaled(t, CostModel.load("baseline", "MNQ"), SPEC["reference_price"])["r"]
        idx = draw_days(len(rows), SPEC["horizon_days"], SPEC["block_days"], SPEC["paths"], SPEC["seed"])
        acct = {}
        for prod, cfg in payout.PRODUCTS.items():
            rules = RuleSet.load(cfg)
            pol = payout.Policy("fixed", contracts=SPEC["contracts"])
            base = day_table(t, rows, CostModel.load("baseline", "MNQ"), SPEC["reference_price"], f.atr_pct, {"enabled": False})
            adv = day_table(t, rows, CostModel.load("adverse", "MNQ"), SPEC["reference_price"], f.atr_pct, {"enabled": False})
            for sc, tb in (("baseline", base), ("adverse", adv), ("half_edge", payout.edge_scaled(base, 0.5)), ("no_edge", payout.edge_scaled(base, 0.0))):
                acct[f"{prod} | {sc}"] = payout.summary(payout.simulate(tb, idx, rules, pol, "MNQ"), rules)
        out[name] = {"trades": [[str(s.dates[x["row"]]), int(x["side"]), int(x["in_slot"]), int(x["out_slot"]), str(x["reason"]), round(float(v), 6)] for x, v in zip(t, r)],
                     "account": acct}
    return out


def same(a, b, tol):
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol * max(1.0, abs(a))
    return a == b


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data")
    ap.add_argument("--emit", action="store_true", help="print fresh results instead of comparing them")
    a = ap.parse_args()
    got = {"synthetic": synthetic()}
    if a.data:
        got["real"] = real(a.data)
    if a.emit:
        print(json.dumps(got))
        sys.exit(0)
    res = {"synthetic": same(json.loads((HERE / "expected" / "synthetic.json").read_text()), got["synthetic"], 1e-9)}
    if a.data:
        for k, v in got["real"].items():
            want = json.loads((HERE / "expected" / f"{k}.json").read_text())
            res[f"{k}_trades"] = same(want["trades"], v["trades"], 1e-5)
            res[f"{k}_account"] = same(want["account"], json.loads(json.dumps(v["account"])), 1e-6)
    print(json.dumps(res))
    sys.exit(0 if all(res.values()) else 1)
