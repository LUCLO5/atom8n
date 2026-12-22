"""Simulated broker used by both the backtest engine and paper trading."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..costs import CostModel
from ..fills import TICK, Kind, fill_price
from ..instruments import INSTRUMENTS
from ..risk import ApprovedOrder, RiskManager
from .base import Fill


@dataclass
class Working:
    order_id: str
    order: ApprovedOrder
    expiry: int
    group: str
    active_from: int
    triggered: bool = False


@dataclass
class Position:
    order_id: str
    strategy: str
    root: str
    side: int
    qty: int
    entry: float
    raw_entry: float
    stop: float
    target: float | None
    exit_slot: int
    trail: float | None
    in_slot: int
    peak: float
    exit_at_open: str = ""
    worst: float = 0.0
    entry_market: bool = True
    planned_risk: float = 0.0
    fees: float = 0.0


@dataclass
class PaperBroker:
    risk: RiskManager
    costs: dict[str, CostModel]
    working: dict[str, Working] = field(default_factory=dict)
    open: dict[str, Position] = field(default_factory=dict)
    connected: bool = True
    last: float = float("nan")

    def healthy(self) -> bool:
        return self.connected

    def positions(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for p in self.open.values():
            out[p.root] = out.get(p.root, 0) + p.side * p.qty
        return out

    def submit(self, order_id: str, order: ApprovedOrder, expiry: int = 10**9, group: str = "",
               active_from: int = 0) -> bool:
        if order_id in self.working or order_id in self.open:
            return True  # idempotent: a retry is not a second order
        if not self.connected:
            raise ConnectionError("paper broker disconnected")
        if not self.risk.redeem(order):
            raise PermissionError("order was not approved by the risk manager")
        self.working[order_id] = Working(order_id, order, expiry, group, active_from)
        return True

    def cancel(self, order_id: str) -> None:
        self.working.pop(order_id, None)

    def _exit(self, p: Position, raw: float, slot: int, kind: str) -> Fill:
        slip = 0.0 if kind == "target" else self.costs[p.root].slip(p.raw_entry)
        del self.open[p.order_id]
        return Fill(p.order_id, p.root, -p.side, p.qty, raw - p.side * slip, raw, kind, slot,
                    self.costs[p.root].fee_side * p.qty)

    def flatten(self, slot: int, reason: str = "flatten") -> list[Fill]:
        self.working.clear()
        return [self._exit(p, self.last, slot, reason) for p in list(self.open.values())]

    def on_bar(self, slot: int, o: float, h: float, l: float, c: float) -> list[Fill]:
        """Process one bar: exits at the open, then stops, then targets, then new entries."""
        if o != o:
            for w in [w for w in self.working.values() if slot > w.expiry]:
                self.cancel(w.order_id)
            return []
        fills: list[Fill] = []
        for p in list(self.open.values()):
            fills += self._manage(p, slot, o, h, l, fresh=False)
        cands = []
        for w in list(self.working.values()):
            if slot > w.expiry:
                self.cancel(w.order_id)
                continue
            if slot < w.active_from:
                continue
            q = w.order.request
            px, w.triggered = fill_price(q.kind, q.side, o, h, l, q.price, q.limit, w.triggered)
            if px is not None:
                cands.append((abs(px - o), w.order_id, px))
        for _, oid, px in sorted(cands, key=lambda z: z[0]):
            if oid not in self.working:
                continue
            w = self.working.pop(oid)
            for other in [x.order_id for x in self.working.values() if w.group and x.group == w.group]:
                self.cancel(other)
            fills += self._enter(w, px, slot, o, h, l)
        self.last = c
        for p in self.open.values():
            p.peak = max(p.peak, p.side * (h if p.side > 0 else l))
            if p.trail:
                lv = p.side * (p.peak - p.trail)
                lv = np.floor(lv / TICK + 1e-9) * TICK if p.side > 0 else np.ceil(lv / TICK - 1e-9) * TICK
                p.stop = max(p.stop, float(lv)) if p.side > 0 else min(p.stop, float(lv))
        return fills

    meta: dict[str, dict[str, float]] = field(default_factory=dict)

    def _enter(self, w: Working, px: float, slot: int, o: float, h: float, l: float) -> list[Fill]:
        q = w.order.request
        if q.side * (px - q.stop) <= 0:
            return []
        m = self.meta.get(w.order_id, {})
        exit_slot = int(m.get("exit_slot", 10**9))
        if slot >= exit_slot:
            return []
        cm = self.costs[q.root]
        slip = 0.0 if q.kind == Kind.LIMIT else cm.slip(px)
        fee = cm.fee_side * w.order.qty
        ref = q.price if q.price else px
        p = Position(w.order_id, q.strategy, q.root, q.side, w.order.qty, px + q.side * slip, px, q.stop, q.target,
                     exit_slot, m.get("trail"), slot, -float("inf"), entry_market=q.kind == Kind.MARKET,
                     planned_risk=q.side * (ref - q.stop), fees=fee)
        self.open[w.order_id] = p
        out = [Fill(w.order_id, q.root, q.side, w.order.qty, p.entry, px, "entry", slot, fee)]
        return out + self._manage(p, slot, o, h, l, fresh=True)

    def _manage(self, p: Position, slot: int, o: float, h: float, l: float, fresh: bool) -> list[Fill]:
        if not fresh:
            if slot >= p.exit_slot:
                return [self._exit(p, o, slot, "time")]
            if p.exit_at_open:
                return [self._exit(p, o, slot, p.exit_at_open)]
        adv, fav = (l, h) if p.side > 0 else (h, l)
        if p.side * (adv - p.stop) <= 0:
            raw = p.stop if fresh else (min(o, p.stop) if p.side > 0 else max(o, p.stop))
            p.worst = max(p.worst, p.side * (p.entry - raw))
            return [self._exit(p, raw, slot, "stop")]
        p.worst = max(p.worst, p.side * (p.entry - adv))
        t = p.target
        if t is not None and t == t and (not fresh or p.entry_market) and p.side * (fav - t) >= TICK:
            return [self._exit(p, t, slot, "target")]
        return []

    def unrealized_worst(self, h: float, l: float) -> float:
        """Open loss at the bar's worst point, across all positions together."""
        return sum(
            p.side * ((l if p.side > 0 else h) - p.entry) * p.qty * INSTRUMENTS[p.root].multiplier
            for p in self.open.values()
        )
