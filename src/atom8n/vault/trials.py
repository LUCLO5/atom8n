"""The trial count. It covers every round, every descendant and every failure, and it never goes down."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import ROOT, load_yaml
from .store import Events, HistoryError

LEDGER = ROOT / "research" / "ledger.jsonl"


def rows(path: Path = LEDGER) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text().splitlines() if x] if path.exists() else []


def count(ev: Events, path: Path = LEDGER) -> int:
    """Distinct settings ever run, plus the exploratory looks. A renamed copy counts again, which is the strict way."""
    seen = {(r["strategy"], json.dumps(r["params"], sort_keys=True)) for r in rows(path)}
    n = len(seen) + int(load_yaml("protocol_v3.yaml")["budget"]["exploration_looks"])
    high = max((r["count"] for r in ev.of("TRIAL_COUNT")), default=0)
    if n < high:
        raise HistoryError(f"the ledger now shows {n} trials but {high} were counted before. History is missing")
    return n


def mark(ev: Events, path: Path = LEDGER) -> int:
    n = count(ev, path)
    if n > max((r["count"] for r in ev.of("TRIAL_COUNT")), default=0):
        ev.add("TRIAL_COUNT", count=n)
    return n


def add(rec: dict[str, Any], path: Path = LEDGER) -> None:
    for k in ("strategy", "params", "experiment", "parent", "root"):
        if k not in rec:
            raise ValueError(f"a trial needs {k}")
    with path.open("a") as f:
        f.write(json.dumps(rec, default=float) + "\n")


def by_family(path: Path = LEDGER) -> dict[str, int]:
    """Settings tried per root strategy, descendants included."""
    out: dict[str, set[str]] = {}
    for r in rows(path):
        out.setdefault(r.get("root", r["strategy"]), set()).add(r["strategy"] + json.dumps(r["params"], sort_keys=True))
    return {k: len(v) for k, v in out.items()}
