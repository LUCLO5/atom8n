"""Paper trading, bar by bar, with the same strategy, risk and order code as the backtest.

There is no live-money path in this version. `live_gate` lists what would have to be true first.
"""

from __future__ import annotations

import datetime as dt
import os
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np

from .brokers.paper import Position, Working
from .calendar import MINUTES, is_standard_day
from .config import load_yaml
from .data import Sessions
from .engine import Engine, Sleeve
from .features import Features
from .monitoring import Monitor
from .oms import OrderStore
from .risk import ApprovedOrder, OrderRequest, RiskConfig
from .rules import Account, Phase, RuleSet, Status

HISTORY = 160  # sessions of context: enough for every indicator in the library


def live_gate(verdict: dict[str, Any] | None, rules: RuleSet, env: dict[str, str] | None = None) -> list[str]:
    """Everything that blocks live trading. An empty list is necessary, not sufficient."""
    env = dict(os.environ) if env is None else env
    out = []
    if not verdict or verdict.get("status") != "PASS":
        out.append(f"strategy status is {verdict.get('status') if verdict else 'missing'}, PASS required")
    out += [f"account rule not verified: {k}" for k in rules.unverified()]
    if env.get("ATOM8N_MODE") != "live" or env.get("ATOM8N_LIVE_ACK") != "I accept the risk of real losses":
        out.append("explicit live opt-in not given")
    out.append("no verified live broker adapter exists in this version")
    return out


class PaperRunner:
    """Feed it closed one-minute bars. State survives a restart at any bar."""

    def __init__(self, history: Sessions, sleeves: list[Sleeve], rules: RuleSet, cfg: RiskConfig, state: Path | None,
                 phase: Phase = Phase.EVAL) -> None:
        self.hist = history
        self.sleeves = sleeves
        self.keep = max([HISTORY, *(sl.strategy.history for sl in sleeves)])
        self.mon = Monitor(state)
        store = OrderStore(state / "orders.db" if state else ":memory:")
        self.engine = Engine(history, sleeves, rules, cfg, phase=phase, store=store)
        self.engine.risk.kill_file = state / "KILL" if state else None
        self.day: Sessions | None = None
        self.date = ""
        self.last_slot = -1
        self._restore()

    # ---- one trading date --------------------------------------------------------------------
    def start_day(self, date: str, symbol: str, prev: np.ndarray, tradable: bool = True) -> None:
        if self.date == date:
            return  # resumed mid-session: counters were restored
        if self.date:
            self.end_day()
        self.date, self.last_slot = date, -1
        self._blank(date, symbol, prev, tradable)
        self.engine.account.start_session()
        self.engine.risk.start_session()
        self.engine.count = [0] * len(self.sleeves)
        self.mon.log("session_start", date=date, balance=self.engine.account.balance, floor=self.engine.account.floor)

    def _blank(self, date: str, symbol: str, prev: np.ndarray, tradable: bool) -> None:
        h = self.hist
        nan = np.full((1, MINUTES), np.nan)
        self.day = Sessions(
            np.append(h.dates, np.datetime64(date)), np.append(h.symbols, symbol), np.r_[h.o, nan], np.r_[h.h, nan], np.r_[h.l, nan], np.r_[h.c, nan],
            np.r_[h.v, np.zeros((1, MINUTES), h.v.dtype)], np.r_[h.prev, prev[None]], np.append(h.tradable, tradable), now=-1)

    def on_bar(self, slot: int, o: float, h: float, l: float, c: float, v: int, age_seconds: float = 0.0,
               backlog: bool = False) -> None:
        """`backlog` bars rebuild today's picture and manage open positions, but never open new ones."""
        if self.day is None:
            raise RuntimeError("start_day first")
        if slot <= self.last_slot:
            self.mon.log("bar_ignored", "warning", slot=slot, last=self.last_slot)
            return
        e, d = self.engine, self.day
        row = len(d) - 1
        for a, x in ((d.o, o), (d.h, h), (d.l, l), (d.c, c), (d.v, v)):
            a[row, slot] = x
        self.last_slot = slot
        if not backlog and age_seconds > e.risk.cfg.max_data_age_seconds:
            e.risk.halt(f"stale data: {age_seconds:.0f}s old")
            self.mon.log("stale_data", "critical", age=age_seconds)
        s = replace(d, now=slot)
        e.s, e.f = s, Features(s)
        sigs = [sl.strategy.generate(s, e.f, sl.params) for sl in self.sleeves]
        new = [[q for q in g.intents[g.intents["row"] == row] if q["slot"] == slot] for g in sigs]
        if backlog:
            new = [[] for _ in sigs]
        n = len(e.trades)
        if e.risk.killed() and e.broker.open:
            e.broker.last = o
            e.book(e.broker.flatten(slot, "kill_switch"), row)
        elif e.account.status is Status.ACTIVE:
            e.on_bar(row, slot, (o, h, l, c), new, sigs)
        for t in e.trades[n:]:
            self.mon.log("trade", **t)
        if e.account.status is not Status.ACTIVE:
            self.mon.log("account_closed", "critical", status=str(e.account.status), why=e.account.fail_reason)
        if not e.oms.reconcile():
            self.mon.log("reconcile_failed", "critical", why=e.risk.halted)
        self._save()

    def end_day(self) -> None:
        e = self.engine
        e.book(e.broker.flatten(MINUTES - 1, "flatten"), len(self.hist))
        if e.account.status is Status.ACTIVE:
            e.account.end_session()
        if self.day is not None:
            d = replace(self.day, now=MINUTES - 1)
            keep = slice(-self.keep, None)
            self.hist = Sessions(**{k: getattr(d, k)[keep] for k in
                                    ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")})
        self.mon.log("session_end", date=self.date, balance=e.account.balance, floor=e.account.floor)
        self.date = ""
        self._save()

    # ---- durable state -------------------------------------------------------------------------
    def _save(self) -> None:
        e, st = self.engine, self.engine.oms.store
        acct = {k: v for k, v in asdict_shallow(e.account).items() if k != "rules"}
        st.set("snapshot", {
            "date": self.date, "slot": self.last_slot, "account": acct, "trades_today": e.risk.trades_today,
            "losses": e.risk.losses_in_row, "halted": e.risk.halted, "count": getattr(e, "count", []),
            "open": [asdict(p) for p in e.broker.open.values()], "meta": e.broker.meta,
            "entries": {k: f.__dict__ for k, f in e._entry.items()},
            "working": [{**w.__dict__, "order": {"request": w.order.request.__dict__, "qty": w.order.qty}}
                        for w in e.broker.working.values()],
            "bars": [] if self.day is None else [
                [int(i), *(float(a[-1, i]) for a in (self.day.o, self.day.h, self.day.l, self.day.c)), int(self.day.v[-1, i])]
                for i in np.flatnonzero(~np.isnan(self.day.c[-1]))],
            "day": None if self.day is None else [str(self.day.symbols[-1]), self.day.prev[-1].tolist(), bool(self.day.tradable[-1])],
        })

    def _restore(self) -> None:
        from .brokers.base import Fill

        e, s = self.engine, self.engine.oms.store.get("snapshot")
        if not s:
            return
        a = s["account"]
        a["phase"], a["status"] = Phase(a["phase"]), Status(a["status"])
        e.account = Account(rules=e.rules, **a)
        e.risk.trades_today, e.risk.losses_in_row, e.risk.halted = s["trades_today"], s["losses"], s["halted"]
        e.count = s["count"] or [0] * len(self.sleeves)
        e.broker.open = {p["order_id"]: Position(**p) for p in s["open"]}
        e.broker.meta = s["meta"]
        e.broker.working = {
            w["order_id"]: Working(**{**w, "order": ApprovedOrder(OrderRequest(**w["order"]["request"]), w["order"]["qty"], "restored")})
            for w in s["working"]}
        e._entry = {k: Fill(**f) for k, f in s["entries"].items()}
        if s["date"] and s["day"]:
            sym, prev, trad = s["day"]
            self._blank(s["date"], sym, np.array(prev, float), trad)
            assert self.day is not None
            for i, *x in s["bars"]:
                for arr, val in zip((self.day.o, self.day.h, self.day.l, self.day.c, self.day.v), x):
                    arr[-1, i] = val
            self.date, self.last_slot = s["date"], s["slot"]
        e.oms.reconcile()
        self.mon.log("restored", date=self.date, slot=self.last_slot, halted=e.risk.halted)


def asdict_shallow(x: Any) -> dict[str, Any]:
    return {k: getattr(x, k) for k in x.__dataclass_fields__}


def replay(full: Sessions, sleeve: Sleeve, start: str, end: str, state: Path | None, log: Any = print) -> PaperRunner:
    """Paper-trade recorded sessions one bar at a time. Refuses to peek at the research holdout."""
    P = load_yaml("protocol.yaml")["partitions"]["holdout"]
    if end >= P[0]:
        raise PermissionError(f"replay past {P[0]} would reveal the sealed holdout; choose an earlier end date")
    rows = full.between(start, end)
    if not len(rows):
        raise ValueError("no sessions in that range")
    a = max(0, int(rows[0]) - max(HISTORY, sleeve.strategy.history))
    keys = ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")
    hist = Sessions(**{k: getattr(full, k)[a : rows[0]] for k in keys})
    r = PaperRunner(hist, [sleeve], RuleSet.load(), RiskConfig.load(), state)
    for row in rows:
        r.start_day(str(full.dates[row]), str(full.symbols[row]), full.prev[row], bool(full.tradable[row]))
        for t in np.flatnonzero(~np.isnan(full.c[row])):
            if t <= r.last_slot:
                continue
            r.on_bar(int(t), float(full.o[row, t]), float(full.h[row, t]), float(full.l[row, t]), float(full.c[row, t]),
                     int(full.v[row, t]))
        r.end_day()
        log(f"{full.dates[row]} balance {r.engine.account.balance:,.2f} floor {r.engine.account.floor:,.2f} trades {len(r.engine.trades)}")
        if r.engine.account.status is not Status.ACTIVE or r.engine.risk.killed():
            log(f"stopped: {r.engine.account.status} {r.engine.account.fail_reason} {r.engine.risk.halted}")
            break
    return r


def feed_lines(r: PaperRunner, lines: list[str], symbol: str, prev: list[float], now: dt.datetime, first: bool) -> None:
    """Pass CSV rows to the runner. Old rows found at start-up are backlog; old rows later mean a stale feed."""
    limit = r.engine.risk.cfg.max_data_age_seconds
    for x in lines:
        ts, *vals = x.split(",")
        t = dt.datetime.fromisoformat(ts)
        if t.tzinfo is None:
            raise ValueError(f"timestamp needs a UTC offset: {ts}")
        ct = t.astimezone(ZoneInfo("America/Chicago"))
        m = ct.hour * 60 + ct.minute
        slot, date = (m - 1020) % 1440, (ct.date() + dt.timedelta(1) if m >= 1020 else ct.date())
        if slot >= MINUTES or (r.date == str(date) and slot <= r.last_slot):
            continue
        r.start_day(str(date), symbol, np.array(prev, float), is_standard_day(date))
        age = (now - t).total_seconds() - 60
        o, h, l, c = (float(y) for y in vals[:4])
        r.on_bar(slot, o, h, l, c, int(float(vals[4])), age, backlog=first and age > limit)


def follow_csv(path: Path, full: Sessions, sleeve: Sleeve, state: Path, symbol: str, prev: list[float]) -> None:
    """Paper-trade a growing CSV of closed bars: ts,open,high,low,close,volume."""
    if (np.datetime64("today") - full.dates[-1]).astype(int) > 7:
        raise ValueError(f"history ends {full.dates[-1]}. The research file stops at 2022 because later data is sealed. "
                         "Following a live feed needs recent history, which means spending the holdout or waiting for new data")
    keys = ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")
    recent = Sessions(**{k: getattr(full, k)[-max(HISTORY, sleeve.strategy.history):] for k in keys})
    r = PaperRunner(recent, [sleeve], RuleSet.load(), RiskConfig.load(), state)
    seen, first, last_new = 0, True, time.monotonic()
    while True:
        text = path.read_text() if path.exists() else ""
        lines = text[: text.rfind("\n") + 1].splitlines()[1:]  # ignore a half-written last row
        if len(lines) > seen:
            feed_lines(r, lines[seen:], symbol, prev, dt.datetime.now(dt.UTC), first)
            seen, first, last_new = len(lines), False, time.monotonic()
        elif r.engine.broker.open and time.monotonic() - last_new > 60 + r.engine.risk.cfg.max_data_age_seconds:
            r.engine.risk.halt("feed stopped with a position open")
            r.mon.log("feed_stopped", "critical", last_slot=r.last_slot)
            last_new = time.monotonic()
        time.sleep(1)


__all__ = ["PaperRunner", "feed_lines", "follow_csv", "live_gate", "replay"]
