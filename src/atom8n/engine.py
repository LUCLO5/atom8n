"""Deterministic event-driven engine: bars -> strategy -> portfolio -> risk -> orders -> broker -> account."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .brokers.base import Fill
from .brokers.paper import PaperBroker
from .calendar import MINUTES, slot_from_str
from .costs import CostModel
from .data import Sessions
from .features import Features
from .instruments import INSTRUMENTS
from .oms import OrderManager, OrderStore, intent_id
from .portfolio import select
from .risk import MarketState, OrderRequest, RiskConfig, RiskManager
from .rules import Account, Phase, RuleSet, Status
from .strategies.base import Strategy


@dataclass(frozen=True)
class Sleeve:
    strategy: Strategy
    params: dict[str, Any] = field(hash=False)
    root: str = "MNQ"


@dataclass
class Result:
    account: Account
    trades: list[dict[str, Any]]
    equity: list[tuple[str, float, float]]  # date, closing balance, floor
    refusals: dict[str, int]


class Engine:
    def __init__(self, s: Sessions, sleeves: list[Sleeve], rules: RuleSet, risk_cfg: RiskConfig,
                 scenario: str = "baseline", phase: Phase = Phase.EVAL, fixed_qty: int | None = None,
                 store: OrderStore | None = None) -> None:
        self.s, self.f, self.sleeves, self.rules = s, Features(s), sleeves, rules
        self.risk = RiskManager(risk_cfg)
        if fixed_qty is not None:  # research cross-checks only: approval still required, size pinned
            self.risk.size = lambda *a, **k: fixed_qty  # type: ignore[method-assign]
        self.costs = {r: CostModel.load(scenario, r) for r in INSTRUMENTS}
        self.broker = PaperBroker(self.risk, self.costs)
        self.oms = OrderManager(self.broker, self.risk, store or OrderStore())
        self.account = Account(rules, phase)
        self.flat_slot = slot_from_str(risk_cfg.flatten_time_ct)
        self.trades: list[dict[str, Any]] = []
        self.refusals: dict[str, int] = {}
        self._entry: dict[str, Fill] = {}
        self._name = {sl.strategy.name: i for i, sl in enumerate(sleeves)}

    def run(self, rows: np.ndarray) -> Result:
        sigs = [sl.strategy.generate(self.s, self.f, sl.params) for sl in self.sleeves]
        by_day: list[dict[int, np.ndarray]] = []
        for sg in sigs:
            r = sg.intents["row"]
            cut = np.flatnonzero(np.r_[True, r[1:] != r[:-1]]) if len(r) else np.array([], int)
            by_day.append({int(r[a]): sg.intents[a:b] for a, b in zip(cut, np.r_[cut[1:], len(r)])})
        eq = []
        for row in rows:
            row = int(row)
            self.day(row, [d.get(row) for d in by_day], sigs)
            eq.append((str(self.s.dates[row]), self.account.balance, self.account.floor))
            if self.account.status is not Status.ACTIVE:
                break
        return Result(self.account, self.trades, eq, self.refusals)

    def day(self, row: int, intents: list[np.ndarray | None], sigs: list[Any]) -> None:
        a, s = self.account, self.s
        a.start_session()
        self.risk.start_session()
        self.count = [0] * len(self.sleeves)
        starts = [int(x["slot"][0]) for x in intents if x is not None and len(x)]
        if starts:
            queue = [dict() for _ in intents]  # type: list[dict[int, list[np.void]]]
            for k, x in enumerate(intents):
                for q in x if x is not None else ():
                    queue[k].setdefault(int(q["slot"]), []).append(q)
            last = max(max(m, default=0) for m in queue)
            for t in range(min(starts), MINUTES):
                bar = float(s.o[row, t]), float(s.h[row, t]), float(s.l[row, t]), float(s.c[row, t])
                self.on_bar(row, t, bar, [m.get(t, []) for m in queue], sigs)
                if a.status is not Status.ACTIVE:
                    break
                if t >= last and not self.broker.open and not self.broker.working:
                    break
        self.book(self.broker.flatten(MINUTES - 1, "flatten"), row)
        if a.status is Status.ACTIVE:
            a.end_session()

    def on_bar(self, row: int, t: int, bar: tuple[float, float, float, float], new: list[list[np.void]],
               sigs: list[Any]) -> None:
        o, h, l, c = bar
        b, a = self.broker, self.account
        if t >= self.flat_slot:
            if o == o:
                b.last = o
            self.book(b.flatten(t, "flatten"), row)
            return
        self.book(b.on_bar(t, o, h, l, c), row)
        if a.status is not Status.ACTIVE:
            return
        if b.open and h == h and a.mark(b.unrealized_worst(h, l)):
            for p in b.open.values():  # forced liquidation: assume the worst print of the bar
                b.last = l if p.side > 0 else h
            self.book(b.flatten(t, "account_rule"), row)
            return
        for p in b.open.values():
            sg = sigs[self._name[p.strategy]]
            fl = sg.exit_long if p.side > 0 else sg.exit_short
            if fl is not None and fl[row, t]:
                p.exit_at_open = "signal"
        reqs, extra = [], {}
        for k, qs in enumerate(new):
            sl = self.sleeves[k]
            busy = any(p.strategy == sl.strategy.name for p in b.open.values()) or any(
                w.order.request.strategy == sl.strategy.name for w in b.working.values())
            if busy or self.count[k] >= sl.strategy.max_trades:
                continue
            for q in qs:
                oid = intent_id(sl.strategy.name, sl.params, str(self.s.dates[row]), t, int(q["side"]), sl.root)
                tgt = float(q["target"])
                reqs.append(OrderRequest(sl.strategy.name, sl.root, int(q["side"]), int(q["kind"]), float(q["price"]),
                                         float(q["stop"]), tgt if tgt == tgt else None, oid))
                extra[oid] = q
        if reqs:
            self.submit(row, t, c if c == c else b.last, select(reqs, self._name), extra)

    def submit(self, row: int, t: int, px: float, reqs: list[OrderRequest], extra: dict[str, Any]) -> None:
        b, ap = self.broker, float(self.f.atr_pct[row])
        mkt = MarketState(t, px, ap if ap == ap else 0.0, connected=b.healthy(), date=str(self.s.dates[row]))
        for rq in reqs:
            q = extra[rq.intent_id]
            cm = self.costs[rq.root]
            ok, why = self.risk.review(rq, self.account, mkt, b.positions(), cm.round_trip_points(rq.price, 2))
            if ok is None:
                self.refusals[why] = self.refusals.get(why, 0) + 1
                continue
            tr = float(q["trail"])
            b.meta[rq.intent_id] = {"exit_slot": int(q["exit_slot"]), **({"trail": tr} if tr == tr else {})}
            self.oms.submit(rq, ok, expiry=int(q["expiry"]) if q["kind"] else t + 5,
                            group=f"{rq.strategy}:{row}:{t}" if q["oco"] >= 0 else "", active_from=t + 1)

    def book(self, fills: list[Fill], row: int) -> None:
        if not fills:
            return
        self.oms.on_fills(fills)
        for f in fills:
            if f.kind == "entry":
                self._entry[f.order_id] = f
                self.risk.on_entry()
                name = self.oms.store.db.execute("SELECT body FROM orders WHERE id=?", (f.order_id,)).fetchone()[0]
                self.count[self._name[json.loads(name)["req"]["strategy"]]] += 1
                continue
            e = self._entry.pop(f.order_id)
            m = INSTRUMENTS[f.root].multiplier
            pnl = e.side * (f.price - e.price) * m * f.qty - e.fee - f.fee
            self.trades.append(dict(row=row, date=str(self.s.dates[row]), side=e.side, qty=f.qty, root=f.root,
                                    in_slot=e.slot, out_slot=f.slot, entry=e.raw, exit=f.raw, reason=f.kind, pnl=pnl,
                                    gross=e.side * (f.raw - e.raw)))
            self.risk.on_exit(pnl)
            self.account.realize(pnl)
