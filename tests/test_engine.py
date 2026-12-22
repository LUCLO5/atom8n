"""Execution realism, look-ahead, and agreement between the two simulators."""

import numpy as np
import pytest

from atom8n.brokers import PaperBroker
from atom8n.calendar import MINUTES, RTH_CLOSE, RTH_OPEN, slot, slot_to_str
from atom8n.costs import CostModel
from atom8n.data import synthetic
from atom8n.engine import Engine, Sleeve
from atom8n.features import Features
from atom8n.fills import Kind, fill_price
from atom8n.kernel import simulate
from atom8n.risk import RiskConfig, RiskManager
from atom8n.rules import Account, RuleSet, Status
from atom8n.strategies import LIBRARY, REGISTRY
from atom8n.strategies.base import Signals, intents

ALL = [(s, p) for s in LIBRARY for p in s.configs()]


def ident(v):
    return v.name if hasattr(v, "name") else "-".join(map(str, v.values()))


def test_fill_rules():
    assert fill_price(Kind.MARKET, 1, 10, 12, 9)[0] == 10
    assert fill_price(Kind.STOP, 1, 13, 14, 12, 11)[0] == 13  # gap through a buy stop: pay the open
    assert fill_price(Kind.STOP, -1, 10, 12, 9, 9.5)[0] == 9.5
    assert fill_price(Kind.LIMIT, 1, 10, 12, 9, 9)[0] is None  # touch is not a fill
    assert fill_price(Kind.LIMIT, 1, 10, 12, 8.75, 9)[0] == 9
    assert fill_price(Kind.LIMIT, 1, 8, 12, 7, 9)[0] == 9  # no price improvement credited
    assert fill_price(Kind.STOP_LIMIT, 1, 13, 14, 12.75, 11, 12) == (None, True)  # gapped past the limit
    assert fill_price(Kind.STOP_LIMIT, 1, 12, 12, 11.75, 11, 12, True)[0] == 12
    assert fill_price(Kind.MARKET, 1, float("nan"), 1, 1)[0] is None


def day(bars, **kw):
    """One hand-made session; bars start at the cash open."""
    s = synthetic(2, seed=1)
    for a in (s.o, s.h, s.l, s.c):
        a[1, :] = 100.0
    for i, (o, h, l, c) in enumerate(bars):
        for a, v in zip((s.o, s.h, s.l, s.c), (o, h, l, c)):
            a[1, RTH_OPEN + i] = v
    x = intents([1], RTH_OPEN, 1, 100.0, 95.0, target=110.0, **kw)
    return simulate(s, Signals(x))[0]


def test_same_bar_stop_and_target_is_a_loss():
    t = day([(100, 100, 100, 100), (100, 100, 100, 100), (100, 115, 94, 112)])
    assert t["reason"] == "stop" and t["gross"] == -5


def test_gap_through_stop_costs_more_than_one_r():
    t = day([(100, 100, 100, 100), (100, 100, 99, 100), (90, 91, 88, 90)])
    assert t["exit"] == 90 and t["gross"] == -10


def test_target_needs_a_trade_through():
    t = day([(100, 100, 100, 100), (100, 110, 100, 105)])
    assert t["reason"] == "time"
    t = day([(100, 100, 100, 100), (100, 110.25, 100, 105)])
    assert t["reason"] == "target" and t["slip_sides"] == 1


def test_no_target_credit_on_a_stop_entry_bar():
    t = day([(100, 100, 100, 100), (99, 120, 99, 100)], kind=Kind.STOP)
    assert t["reason"] == "time"


@pytest.mark.parametrize("strat,p", ALL, ids=ident)
def test_fast_path_equals_event_engine(market, strat, p):
    """Two independent simulators must produce the same trades, for every configuration."""
    s, f = market
    r = RuleSet.load().override(max_loss_limit=1e9, daily_loss_limit_enabled=False, profit_target=1e9, locked_floor=1e9)
    c = RiskConfig.load(max_daily_loss=1e9, max_consecutive_losses=99, max_trades_per_session=99, no_new_entries_after_ct="15:39")
    k = simulate(s, strat.generate(s, f, p), strat.max_trades)
    e = Engine(s, [Sleeve(strat, p)], r, c, fixed_qty=1).run(np.arange(1, len(s)))
    A = [(int(x["row"]), int(x["side"]), int(x["in_slot"]), int(x["out_slot"]), float(x["entry"]), float(x["exit"])) for x in k]
    B = [(x["row"], x["side"], x["in_slot"], x["out_slot"], x["entry"], x["exit"]) for x in e.trades]
    assert A == B
    cm = CostModel.load("baseline", "MNQ")
    net = [float(x["gross"] - cm.round_trip_points(x["entry"], x["slip_sides"])) * 2 for x in k]
    assert np.allclose(net, [x["pnl"] for x in e.trades])


@pytest.mark.parametrize("strat", LIBRARY, ids=ident)
def test_no_look_ahead(market, strat):
    """Erase everything after a moment. Every signal up to that moment must be unchanged."""
    s, f = market
    full = {ident(p): strat.generate(s, f, p) for p in strat.configs()}
    rng = np.random.default_rng(5)
    points = [(int(r), int(t)) for r, t in zip(rng.integers(105, len(s), 5), rng.integers(0, RTH_CLOSE, 5))]
    for p in strat.configs()[:: max(1, len(strat.configs()) // 3)]:
        sig = full[ident(p)]
        x = sig.intents
        own = [(int(q["row"]), int(q["slot"])) for q in x[x["row"] > 100][:3]]  # moments that fire a signal
        for row, now in points + own:
            cut = s.truncate(row, now)
            y = strat.generate(cut, Features(cut), p)
            a = x[(x["row"] < row) | ((x["row"] == row) & (x["slot"] <= now))]
            b = y.intents[(y.intents["row"] < row) | (y.intents["slot"] <= now)]
            assert len(a) == len(b)
            for col in x.dtype.names:
                assert np.allclose(a[col].astype(float), b[col].astype(float), equal_nan=True, rtol=1e-9), (col, row, now)
            for full_x, cut_x in ((sig.exit_long, y.exit_long), (sig.exit_short, y.exit_short)):
                if full_x is not None:
                    assert (full_x[row, : now + 1] == cut_x[row, : now + 1]).all()


def test_flat_before_lucid_cutoff(market):
    s, f = market
    for strat, p in ALL:
        t = simulate(s, strat.generate(s, f, p), strat.max_trades)
        if len(t):
            assert t["out_slot"].max() < slot(15, 45)
            assert (t["risk"] > 0).all()


def test_engine_forces_flat(market):
    s, f = market
    x = intents([5], slot(15, 0), 1, s.c[5, slot(15, 0)], 1.0, exit_slot=MINUTES + 5)

    class Hold:
        name, max_trades = "hold", 1

        def generate(self, *a):
            return Signals(x)

    e = Engine(s, [Sleeve(Hold(), {})], RuleSet.load(), RiskConfig.load(), fixed_qty=1).run(np.array([5]))
    assert e.trades[0]["reason"] == "flatten" and slot_to_str(e.trades[0]["out_slot"]) == "15:40"


def test_account_rule_liquidates_and_stops():
    s = synthetic(3, seed=2)
    for a in (s.o, s.h, s.l, s.c):
        a[1:, :] = 20000.0
    s.l[1, RTH_OPEN + 5] = 18990.0
    s.c[1, RTH_OPEN + 5 :] = 19500.0
    x = intents([1, 2], RTH_OPEN, 1, 20000.0, 1000.0)

    class Big:
        name, max_trades = "big", 1

        def generate(self, *a):
            return Signals(x)

    e = Engine(s, [Sleeve(Big(), {})], RuleSet.load(), RiskConfig.load(), fixed_qty=1).run(np.array([1, 2]))
    assert e.account.status is Status.FAILED
    assert len(e.trades) == 1 and e.trades[0]["reason"] == "account_rule"


def test_engine_is_deterministic(market):
    s, _ = market
    st = REGISTRY["vwap_trend"]
    a, b = (Engine(s, [Sleeve(st, st.configs()[0])], RuleSet.load(), RiskConfig.load()).run(np.arange(1, 100)) for _ in "ab")
    assert a.trades == b.trades and a.equity == b.equity


def test_oco_cancels_other_side():
    rm = RiskManager(RiskConfig.load(max_concurrent_positions=5))
    b = PaperBroker(rm, {r: CostModel.load("baseline", r) for r in ("NQ", "MNQ")})
    from test_risk import mkt, req
    a = Account(RuleSet.load())
    for i, side, px, sl in (("u", 1, 20010.0, 19980.0), ("d", -1, 19990.0, 20020.0)):
        ok, _ = rm.review(req(i, side, px, sl, kind=1), a, mkt(), {}, 2)
        b.submit(i, ok, group="g")
    f = b.on_bar(1, 20000, 20015, 19995, 20012)
    assert [x.kind for x in f] == ["entry"] and not b.working


def test_look_ahead_test_has_teeth(market):
    """A strategy that peeks one bar ahead must be caught by the same erase-the-future check."""
    s, f = market
    from atom8n.strategies.base import Strategy

    def peek(s, f, p):
        r = np.arange(len(s))
        nxt = s.c[:, RTH_OPEN + 31]
        now = s.c[:, RTH_OPEN + 30]
        side = np.where(np.nan_to_num(nxt) > now, 1, -1)
        return Signals(intents(r, RTH_OPEN + 30, side, now, now - side * 50))

    leaky = Strategy("leak", "leak", "original", peek, {})
    x = leaky.generate(s, f, {}).intents
    diffs = 0
    for row in range(20, 60):
        cut = s.truncate(row, RTH_OPEN + 30)
        y = leaky.generate(cut, Features(cut), {}).intents
        diffs += int(x[x["row"] == row]["side"][0] != y[y["row"] == row]["side"][0])
    assert diffs > 5


def test_no_signal_while_the_market_is_halted():
    """Regression: March 2020 circuit breakers. No print at decision time means no trade, in both simulators."""
    s = synthetic(40, seed=4)
    st = REGISTRY["gap"]
    p = {"mode": "follow", "min_gap": 0.0}
    x = st.generate(s, Features(s), p).intents
    r = int(x["row"][-1])
    for a in (s.o, s.h, s.l, s.c):
        a[r, RTH_OPEN + 10 : RTH_OPEN + 20] = np.nan
    assert r not in st.generate(s, Features(s), p).intents["row"]


def test_exit_during_a_halt_waits_for_the_next_print():
    """Regression: the 15:15-15:30 CT halt. Both simulators must exit at the reopening price."""
    s = synthetic(3, seed=6)
    a, z = slot(15, 15), slot(15, 30)
    for x in (s.o, s.h, s.l, s.c):
        x[1, a:z] = np.nan
    s.o[1, z] += 5
    s.h[1, z] = max(s.h[1, z], s.o[1, z])
    c = s.c[1, slot(14, 59)]
    x = intents([1], slot(14, 59), 1, c, c - 5000, exit_slot=slot(15, 20))
    t = simulate(s, Signals(x))[0]
    assert t["exit"] == s.o[1, z] and t["out_slot"] == z
