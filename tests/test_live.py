"""Paper trading must equal the backtest, survive restarts, and never unlock real money."""

import numpy as np
import pytest

from atom8n.data import Sessions
from atom8n.engine import Engine, Sleeve
from atom8n.live import PaperRunner, live_gate, replay
from atom8n.monitoring import Monitor
from atom8n.risk import RiskConfig
from atom8n.rules import RuleSet
from atom8n.strategies import REGISTRY

KEYS = ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")
CFG = dict(max_risk_per_trade=900, risk_fraction_of_buffer=0.5, max_daily_loss=1100)


def feed(r, s, rows, stop_at=None, step=1):
    for row in rows:
        r.start_day(str(s.dates[row]), "TEST", s.prev[row])
        for t in range(900, 1376, step):
            if t <= r.last_slot:
                continue
            r.on_bar(t, *(float(x[row, t]) for x in (s.o, s.h, s.l, s.c)), int(s.v[row, t]))
            if stop_at == (row, t):
                return
        r.end_day()


def hist(s, n):
    return Sessions(**{k: getattr(s, k)[:n] for k in KEYS})


@pytest.mark.parametrize("name", ["vwap_trend", "orb", "donchian"])
def test_paper_equals_backtest(market, name):
    s, _ = market
    st = REGISTRY[name]
    sl = Sleeve(st, st.configs()[0])
    rows = range(100, 104)
    e = Engine(s, [sl], RuleSet.load(), RiskConfig.load(**CFG)).run(np.array(rows))
    r = PaperRunner(hist(s, 100), [sl], RuleSet.load(), RiskConfig.load(**CFG), None)
    feed(r, s, rows)
    strip = lambda ts: [{k: v for k, v in t.items() if k != "row"} for t in ts]  # noqa: E731
    assert e.trades and strip(r.engine.trades) == strip(e.trades)
    assert r.engine.account.balance == pytest.approx(e.account.balance)


def test_restart_mid_trade_changes_nothing(market, tmp_path):
    s, _ = market
    st = REGISTRY["vwap_trend"]
    sl = Sleeve(st, st.configs()[0])
    whole = PaperRunner(hist(s, 100), [sl], RuleSet.load(), RiskConfig.load(**CFG), tmp_path / "a")
    feed(whole, s, [100])
    t0 = whole.engine.trades[0]
    cut = (t0["in_slot"] + t0["out_slot"]) // 2
    first = PaperRunner(hist(s, 100), [sl], RuleSet.load(), RiskConfig.load(**CFG), tmp_path / "b")
    feed(first, s, [100], stop_at=(100, cut))
    assert first.engine.broker.open
    second = PaperRunner(hist(s, 100), [sl], RuleSet.load(), RiskConfig.load(**CFG), tmp_path / "b")
    assert second.engine.broker.positions() == first.engine.broker.positions() and not second.engine.risk.killed()
    feed(second, s, [100])
    assert second.engine.account.balance == pytest.approx(whole.engine.account.balance)


def test_kill_file_flattens_and_blocks(market, tmp_path):
    s, _ = market
    st = REGISTRY["vwap_trend"]
    r = PaperRunner(hist(s, 100), [Sleeve(st, st.configs()[0])], RuleSet.load(), RiskConfig.load(**CFG), tmp_path)
    r.start_day(str(s.dates[100]), "TEST", s.prev[100])
    for t in range(900, 1376):
        r.on_bar(t, *(float(x[100, t]) for x in (s.o, s.h, s.l, s.c)), 1)
        if r.engine.broker.open:
            (tmp_path / "KILL").touch()
            r.on_bar(t + 1, *(float(x[100, t + 1]) for x in (s.o, s.h, s.l, s.c)), 1)
            break
    assert not r.engine.broker.open and r.engine.trades[-1]["reason"] == "kill_switch"
    assert not Monitor.health(r, 0)["ok"]


def test_stale_data_halts(market):
    s, _ = market
    st = REGISTRY["orb"]
    r = PaperRunner(hist(s, 100), [Sleeve(st, st.configs()[0])], RuleSet.load(), RiskConfig.load(), None)
    r.start_day(str(s.dates[100]), "TEST", s.prev[100])
    r.on_bar(900, 1, 1, 1, 1, 1, age_seconds=300)
    assert r.engine.risk.killed()


def test_live_is_blocked_even_with_opt_in_and_a_pass():
    env = {"ATOM8N_MODE": "live", "ATOM8N_LIVE_ACK": "I accept the risk of real losses"}
    b = live_gate({"status": "PASS"}, RuleSet.load(), env)
    assert any("mll_counts_unrealized" in x for x in b) and any("adapter" in x for x in b)
    assert any("missing" in x for x in live_gate(None, RuleSet.load(), {}))


def test_replay_refuses_the_holdout(market):
    s, _ = market
    st = REGISTRY["orb"]
    with pytest.raises(PermissionError, match="holdout"):
        replay(s, Sleeve(st, st.configs()[0]), "2022-12-01", "2023-01-05", None)


def test_live_feed_backlog_then_fresh_then_stale(market):
    """Starting mid-session must not trip the stale-data halt or open trades on old bars; a late bar must."""
    import datetime as dt

    from atom8n.live import feed_lines
    s, _ = market
    st = REGISTRY["vwap_trend"]
    r = PaperRunner(hist(s, 100), [Sleeve(st, st.configs()[0])], RuleSet.load(), RiskConfig.load(**CFG), None)
    t0 = dt.datetime(2024, 6, 4, 13, 30, tzinfo=dt.UTC)  # 8:30 CT in summer time
    rows = [f"{(t0 + dt.timedelta(minutes=i)).isoformat()},{s.o[100, 930 + i]},{s.h[100, 930 + i]},"
            f"{s.l[100, 930 + i]},{s.c[100, 930 + i]},100" for i in range(300)]
    prev = [float(x) for x in s.prev[100]]
    feed_lines(r, rows[:200], "TEST", prev, t0 + dt.timedelta(minutes=201), True)
    assert r.last_slot == 930 + 199 and not r.engine.risk.killed()
    assert not r.engine.trades and not r.engine.broker.open  # nothing opened on old bars
    for i in range(200, 299):
        feed_lines(r, [rows[i]], "TEST", prev, t0 + dt.timedelta(minutes=i + 1, seconds=2), False)
    assert not r.engine.risk.killed()
    feed_lines(r, [rows[299]], "TEST", prev, t0 + dt.timedelta(minutes=310), False)
    assert r.engine.risk.killed()
    with pytest.raises(ValueError, match="offset"):
        feed_lines(r, ["2024-06-04T20:00:00,1,1,1,1,1"], "TEST", prev, t0, False)
