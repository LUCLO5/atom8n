"""One look at unseen data, fully written down first. Pass, fail or inconclusive, the data is then used up."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from .. import validation
from ..config import ROOT
from ..data import Sessions
from ..features import Features
from . import datasets, safety
from .lineage import Line
from .store import Events

FOLDER = ROOT / "research" / "validations"
REQUIRED = ("id", "strategy", "strategy_digest", "setting", "dataset", "start", "end", "execution", "account_rules", "primary_metric", "secondary_metrics",
            "pass_if", "min_trades", "method", "decision_rule", "schedule")
OPS = {">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}


def preregister(ev: Events, doc: dict[str, Any], lineage_consumed: frozenset[str] = frozenset(), folder: Path = FOLDER) -> Path:
    """`lineage_consumed` names every dataset that shaped this strategy or any ancestor."""
    missing = [k for k in REQUIRED if doc.get(k) in (None, "", [], {})]
    if missing:
        raise ValueError(f"a one-shot test must state {', '.join(missing)}")
    d = datasets.validation_allowed(ev, doc["dataset"], doc["id"])
    if doc["dataset"] in lineage_consumed:
        raise datasets.DataRefused(f"{doc['dataset']} shaped this strategy or an ancestor of it")
    if d["kind"] == datasets.SEALED:
        raise datasets.DataRefused("the sealed holdout opens only through atom8n.holdout.unseal, with the owner's written approval")
    if not (d["start"] <= doc["start"] <= doc["end"] <= (d["end"] or "9999-12-31")):
        raise ValueError("the test dates fall outside the dataset")
    p = safety.guard(folder / f"{doc['id']}.yaml")
    if p.exists():
        raise FileExistsError(f"{doc['id']} is already registered")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(doc, sort_keys=False, width=110))
    ev.add("VALIDATION_REGISTERED", id=doc["id"], strategy=doc["strategy"], digest=doc["strategy_digest"], dataset=doc["dataset"])
    return p


def score(line: Line, s: Sessions, start: str, end: str, ref: float, seed: int) -> dict[str, Any]:
    """The preregistered metrics for one frozen strategy. No setting is chosen here."""
    rows = s.between(start, end)
    rows = rows[s.tradable[rows]]
    t = line.trades(s, Features(s))
    return validation.metrics(t[np.isin(t["row"], rows)], rows, "MNQ", ref, seed, 2000)


def decide(doc: dict[str, Any], m: dict[str, Any]) -> str:
    if m["trades"] < doc["min_trades"]:
        return "INCONCLUSIVE"
    return "PASS" if all(OPS[op](m[k], v) for k, (op, v) in doc["pass_if"].items()) else "FAIL"


def record(ev: Events, vid: str, digest: str, m: dict[str, Any], folder: Path = FOLDER) -> str:
    """Write the outcome once and mark the data as used, whatever the outcome."""
    doc = yaml.safe_load((folder / f"{vid}.yaml").read_text())
    if digest != doc["strategy_digest"]:
        raise PermissionError("the strategy is not the one that was registered")
    if any(r["validation"] == vid for r in ev.of("INDEPENDENT_RESULT")):
        raise PermissionError(f"{vid} has already been run once")
    datasets.validation_allowed(ev, doc["dataset"], vid)
    out = decide(doc, m)
    datasets.consume(ev, doc["dataset"], vid, f"one-shot test of {doc['strategy']}: {out}")
    ev.add("INDEPENDENT_RESULT", validation=vid, id=doc["strategy"], outcome=out, passed=out == "PASS", metrics=m)
    (folder / f"{vid}.json").write_text(json.dumps({"outcome": out, "metrics": m}, indent=1, default=float))
    return out
