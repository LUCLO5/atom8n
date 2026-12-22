"""Append-only, hash-chained event log. The vault's history lives here; every other vault file is rebuilt from it."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from ..config import ROOT

VAULT = ROOT / "research" / "vault"
EVENTS = VAULT / "events.jsonl"


class HistoryError(RuntimeError):
    """Research history was edited, shortened or reset."""


def _hash(prev: str, body: dict[str, Any]) -> str:
    return hashlib.sha256((prev + json.dumps(body, sort_keys=True, default=float)).encode()).hexdigest()


class Events:
    def __init__(self, path: Path = EVENTS) -> None:
        self.path = path
        self.rows: list[dict[str, Any]] = []
        self.sync()

    def sync(self) -> None:
        """Pick up whatever another part of the program has appended."""
        self.rows[:] = [json.loads(x) for x in self.path.read_text().splitlines() if x] if self.path.exists() else []
        self.verify()

    def verify(self) -> None:
        prev = ""
        for i, r in enumerate(self.rows):
            body = {k: v for k, v in r.items() if k != "hash"}
            if r["hash"] != _hash(prev, body):
                raise HistoryError(f"{self.path.name} line {i + 1} was changed or removed")
            prev = r["hash"]

    def add(self, event: str, **data: Any) -> dict[str, Any]:
        self.sync()
        body = json.loads(json.dumps({"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "event": event, **data}, default=float))
        rec = {**body, "hash": _hash(self.rows[-1]["hash"] if self.rows else "", body)}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        self.rows.append(rec)
        return rec

    def of(self, *names: str) -> list[dict[str, Any]]:
        self.sync()
        return [r for r in self.rows if r["event"] in names]


def only_grew(path: Path, ref: str = "HEAD") -> None:
    """An append-only file must start with exactly what was last committed."""
    r = subprocess.run(["git", "show", f"{ref}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT, capture_output=True)
    if r.returncode == 0 and not (path.exists() and path.read_bytes().startswith(r.stdout)):
        raise HistoryError(f"{path.name} no longer contains its committed history")
