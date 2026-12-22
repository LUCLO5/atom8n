"""Structured logs, health checks and alerts. Nothing is sent off this machine."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .risk import utcnow


class Monitor:
    def __init__(self, directory: Path | None) -> None:
        self.dir = directory
        if directory:
            directory.mkdir(parents=True, exist_ok=True)

    def log(self, event: str, level: str = "info", **data: Any) -> None:
        rec = {"at": utcnow().isoformat(timespec="milliseconds"), "level": level, "event": event, **data}
        line = json.dumps(rec, default=str)
        if self.dir:
            with (self.dir / "events.jsonl").open("a") as f:
                f.write(line + "\n")
        if level in ("warning", "critical"):
            print(f"[{level.upper()}] {event} {data}", file=sys.stderr)
            if self.dir:
                with (self.dir / "alerts.jsonl").open("a") as f:
                    f.write(line + "\n")

    @staticmethod
    def health(runner: Any, data_age_seconds: float) -> dict[str, Any]:
        r = runner.engine
        checks = {
            "data_fresh": data_age_seconds <= r.risk.cfg.max_data_age_seconds,
            "broker_connected": r.broker.healthy(),
            "books_match_broker": r.broker.positions() == r.oms.store.positions(),
            "not_halted": not r.risk.killed(),
            "account_active": r.account.status == "active",
        }
        return {"ok": all(checks.values()), **checks}
