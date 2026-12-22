"""A record of a real prop-firm evaluation, kept apart from every simulation.

Records go to state/prospective/, which git ignores: this repository is public. Nothing here connects to a broker,
buys anything or places an order. The owner types in what happened.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import state_dir

HEADER = ("id", "strategy", "strategy_digest", "account", "account_rules", "start")
EVENTS = {
    "signal": ("date", "time_ct", "side", "planned_entry", "planned_stop"),
    "fill": ("date", "time_ct", "side", "contracts", "price", "signal_price", "order"),
    "fee": ("date", "kind", "amount"),
    "day": ("date", "closing_balance", "loss_limit", "drawdown", "rules_followed"),
    "missed": ("date", "why"),
    "outcome": ("date", "result"),  # passed, failed or abandoned
    "payout_received": ("date", "amount"),
}


def folder() -> Path:
    return state_dir() / "prospective"


def start(doc: dict[str, Any], root: Path | None = None) -> Path:
    missing = [k for k in HEADER if not doc.get(k)]
    if missing:
        raise ValueError(f"an evaluation record needs {', '.join(missing)}")
    d = (root or folder()) / doc["id"]
    d.mkdir(parents=True)
    (d / "header.json").write_text(json.dumps({**doc, "kind": "ACTUAL"}, indent=1))
    return d


def log(eid: str, digest: str, event: str, root: Path | None = None, **x: Any) -> None:
    d = (root or folder()) / eid
    h = json.loads((d / "header.json").read_text())
    if digest != h["strategy_digest"]:
        raise PermissionError("the strategy changed during the evaluation. A change is a new challenger and a new evaluation")
    if event not in EVENTS:
        raise ValueError(f"unknown event {event}; use {', '.join(EVENTS)}")
    missing = [k for k in EVENTS[event] if k not in x]
    if missing:
        raise ValueError(f"{event} needs {', '.join(missing)}")
    if any("account_number" in k or "password" in k or "key" in k for k in x):
        raise ValueError("leave account numbers and credentials out")
    with (d / "log.jsonl").open("a") as f:
        f.write(json.dumps({"event": event, **x}) + "\n")


def summary(eid: str, root: Path | None = None) -> dict[str, Any]:
    d = (root or folder()) / eid
    p = d / "log.jsonl"
    rows = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
    of = lambda k: [r for r in rows if r["event"] == k]  # noqa: E731
    slip = [(r["price"] - r["signal_price"]) * (1 if r["side"] == "buy" else -1) for r in of("fill")]
    fees, got = sum(r["amount"] for r in of("fee")), sum(r["amount"] for r in of("payout_received"))
    out = of("outcome")
    return {"kind": "ACTUAL", **json.loads((d / "header.json").read_text()), "result": out[-1]["result"] if out else "running", "end": out[-1]["date"] if out else None,
            "signals": len(of("signal")), "fills": len(of("fill")), "missed": len(of("missed")), "average_slippage_points": sum(slip) / len(slip) if slip else None,
            "fees_paid": fees, "payouts_received": got, "net_cash": got - fees, "worst_drawdown": max((r["drawdown"] for r in of("day")), default=None),
            "days_rules_broken": sum(not r["rules_followed"] for r in of("day"))}
