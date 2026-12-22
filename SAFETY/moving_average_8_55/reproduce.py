"""Check this snapshot with the code and settings stored beside this file.

    python reproduce.py                                    synthetic check, no market data needed
    python reproduce.py --data data/sessions.npz           rebuild every scored trade and compare
    python reproduce.py --data data/sessions.npz --payout  also repeat EXP-507 and compare with its saved result

The last line printed is JSON. Exit code 0 means everything matched.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
os.environ.pop("ATOM8N_CONFIG_DIR", None)
sys.path.insert(0, str(HERE / "src"))

import numpy as np  # noqa: E402

import atom8n  # noqa: E402

assert atom8n.__file__ and Path(atom8n.__file__).is_relative_to(HERE), "wrong package on the path"
from atom8n import data  # noqa: E402
from atom8n.config import load_yaml  # noqa: E402
from atom8n.costs import CostModel  # noqa: E402
from atom8n.features import Features  # noqa: E402
from atom8n.kernel import simulate  # noqa: E402
from atom8n.montecarlo import scaled  # noqa: E402
from atom8n.strategies import REGISTRY  # noqa: E402
from atom8n.vault.measure import Bench, account  # noqa: E402

SPEC = json.loads((HERE / "strategy.json").read_text())
ST = REGISTRY[SPEC["function"]]
NUM = ("side", "in_slot", "out_slot", "entry", "exit", "risk", "gross", "mae")


def trades(s):
    return simulate(s, ST.generate(s, Features(s), SPEC["frozen_params"]), ST.max_trades)


def synthetic():
    return [[int(x["row"]), *(float(x[k]) for k in NUM)] for x in trades(data.synthetic(210, seed=21))]


def real(path):
    s = data.Sessions.load(Path(path))
    a, b = SPEC["years"]
    rows = s.between(f"{a}-01-01", f"{b}-12-31")
    rows = rows[s.tradable[rows]]
    every = trades(s)
    t = every[np.isin(every["row"], rows)]
    r = scaled(t, CostModel.load("baseline", "MNQ"), SPEC["reference_price"])["r"]
    return every, t, rows, [[str(s.dates[x["row"]]), int(x["side"]), int(x["in_slot"]), int(x["out_slot"]), str(x["reason"]), round(float(v), 6)] for x, v in zip(t, r)]


def payout(t, rows):
    n = int(rows.max()) + 1
    b = Bench(None, SimpleNamespace(atr_pct=np.zeros(n)), rows, rows, SPEC["seed"], SPEC["reference_price"], SPEC["horizon_days"], SPEC["block_days"], load_yaml("vault.yaml")["measure"])
    tb = b.tables(t)
    return {p: account(b, tb, p) for p in ("pro", "direct")}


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
    ap.add_argument("--payout", action="store_true")
    ap.add_argument("--emit", action="store_true", help="print fresh results instead of comparing them")
    ap.add_argument("--save-trades", help="write every rebuilt trade to this file")
    a = ap.parse_args()
    got = {"synthetic": synthetic()}
    if a.data:
        every, t, rows, got["frozen_trades"] = real(a.data)
        if a.save_trades:
            np.save(a.save_trades, every)
        if a.payout:
            got["exp507_accounts"] = json.loads(json.dumps(payout(t, rows)))
    if a.emit:
        print(json.dumps(got))
        sys.exit(0)
    res = {}
    for k, v in got.items():
        want = json.loads((HERE / ("results/EXP-507.json" if k == "exp507_accounts" else f"expected/{k}.json")).read_text())
        res[k] = same(want["accounts"] if k == "exp507_accounts" else want, v, 1e-9 if k == "synthetic" else 1e-5)
    print(json.dumps(res))
    sys.exit(0 if all(res.values()) else 1)
