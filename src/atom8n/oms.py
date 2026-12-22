"""Order management: deterministic ids, durable state, restart recovery and reconciliation."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from .brokers.base import Fill
from .risk import ApprovedOrder, OrderRequest, RiskManager


def intent_id(strategy: str, params: dict[str, Any], date: str, slot: int, side: int, root: str) -> str:
    """The same decision always produces the same id, across restarts and machines."""
    key = json.dumps([strategy, params, date, slot, side, root], sort_keys=True, default=str)
    return "a8-" + hashlib.sha256(key.encode()).hexdigest()[:16]


class OrderStore:
    """SQLite journal. `:memory:` in backtests, a file in paper trading."""

    def __init__(self, path: Path | str = ":memory:") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, state TEXT, body TEXT);"
            "CREATE TABLE IF NOT EXISTS fills(n INTEGER PRIMARY KEY, id TEXT, kind TEXT, root TEXT, signed INT, body TEXT);"
            "CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);"
        )

    def state(self, oid: str) -> str | None:
        r = self.db.execute("SELECT state FROM orders WHERE id=?", (oid,)).fetchone()
        return r[0] if r else None

    def put(self, oid: str, state: str, body: dict[str, Any] | None = None) -> None:
        with self.db:
            if body is None:
                self.db.execute("UPDATE orders SET state=? WHERE id=?", (state, oid))
            else:
                self.db.execute("INSERT OR REPLACE INTO orders VALUES(?,?,?)", (oid, state, json.dumps(body, default=str)))

    def fill(self, f: Fill) -> None:
        with self.db:
            self.db.execute("INSERT INTO fills(id,kind,root,signed,body) VALUES(?,?,?,?,?)",
                            (f.order_id, f.kind, f.root, f.side * f.qty, json.dumps(f.__dict__, default=float)))

    def positions(self) -> dict[str, int]:
        q = "SELECT root, SUM(signed) FROM fills GROUP BY root HAVING SUM(signed) != 0"
        return {r: int(n) for r, n in self.db.execute(q)}

    def set(self, k: str, v: Any) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO kv VALUES(?,?)", (k, json.dumps(v, default=str)))

    def get(self, k: str, default: Any = None) -> Any:
        r = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return json.loads(r[0]) if r else default


class OrderManager:
    def __init__(self, broker: Any, risk: RiskManager, store: OrderStore) -> None:
        self.broker, self.risk, self.store = broker, risk, store

    def submit(self, req: OrderRequest, approved: ApprovedOrder, **kw: Any) -> bool:
        """Write-ahead, then send. An id already sent is never sent again."""
        if self.store.state(req.intent_id) is not None:
            return False
        self.store.put(req.intent_id, "PENDING", {"req": req.__dict__, "qty": approved.qty})
        try:
            self.broker.submit(req.intent_id, approved, **kw)
        except ConnectionError:
            self.store.put(req.intent_id, "UNKNOWN")  # may or may not have arrived: do not retry blindly
            self.risk.halt("order state unknown after a connection failure")
            return False
        self.store.put(req.intent_id, "SENT")
        return True

    def on_fills(self, fills: list[Fill]) -> None:
        for f in fills:
            self.store.fill(f)
            self.store.put(f.order_id, "FILLED" if f.kind == "entry" else "CLOSED")

    def reconcile(self) -> bool:
        """Compare our books with the broker's. Any difference halts trading."""
        try:
            theirs = {k: v for k, v in self.broker.positions().items() if v}
        except Exception as e:  # any failure to read positions means the state is unknown
            self.risk.halt(f"cannot read broker positions: {e}")
            return False
        if theirs != self.store.positions():
            self.risk.halt(f"position mismatch: broker {theirs}, books {self.store.positions()}")
            return False
        return True
