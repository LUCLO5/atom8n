"""Nothing trades without the risk manager, and every unknown is a no."""

import ast
from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import atom8n
from atom8n.brokers import PaperBroker
from atom8n.brokers.ninjatrader import NinjaTraderFileBroker
from atom8n.config import ConfigError
from atom8n.costs import CostModel
from atom8n.oms import OrderManager, OrderStore
from atom8n.risk import ApprovedOrder, MarketState, OrderRequest, RiskConfig, RiskManager
from atom8n.rules import Account, RuleSet


def req(i="a", side=1, price=20000.0, stop=19950.0, root="MNQ", kind=0):
    return OrderRequest("t", root, side, kind, price, stop, None, i)


def mkt(**k):
    return MarketState(**{"slot": 1000, "last_price": 20000.0, **k})


@pytest.fixture
def rm():
    return RiskManager(RiskConfig.load())


@pytest.fixture
def acct():
    return Account(RuleSet.load())


def broker(rm):
    return PaperBroker(rm, {r: CostModel.load("baseline", r) for r in ("NQ", "MNQ")})


def test_broker_refuses_unapproved_forged_and_replayed_orders(rm, acct):
    b = broker(rm)
    with pytest.raises(PermissionError):
        b.submit("x", req())  # raw strategy request
    with pytest.raises(PermissionError):
        b.submit("x", ApprovedOrder(req(), 5, "made-up"))
    ok, _ = rm.review(req(), acct, mkt(), {}, 2)
    with pytest.raises(PermissionError):
        broker(RiskManager(RiskConfig.load())).submit("x", ok)  # approved by someone else
    assert b.submit("a", ok)
    b.cancel("a")
    with pytest.raises(PermissionError):
        b.submit("a", ok)  # one approval, one order


def test_strategies_cannot_reach_brokers():
    """Static check: no strategy module imports brokers, orders, risk or accounts."""
    for p in (Path(atom8n.__file__).parent / "strategies").glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text())):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else (
                [a.name for a in node.names] if isinstance(node, ast.Import) else [])
            assert not any(w in n for n in names for w in ("broker", "oms", "risk", "rules", "engine", "live"))


@pytest.mark.parametrize("change", [
    dict(connected=False), dict(reconciled=False), dict(data_age_seconds=91), dict(data_age_seconds=float("nan")),
    dict(last_price=float("nan")), dict(slot=1379),
])
def test_uncertain_state_fails_closed(rm, acct, change):
    assert rm.review(req(), acct, mkt(**change), {}, 2)[0] is None


def test_stop_is_mandatory_and_on_the_right_side(rm, acct):
    assert rm.review(req(stop=float("nan")), acct, mkt(), {}, 2)[0] is None
    assert rm.review(req("b", stop=20010.0), acct, mkt(), {}, 2)[0] is None


def test_duplicates_kill_switch_and_halt(rm, acct, tmp_path):
    assert rm.review(req(), acct, mkt(), {}, 2)[0]
    assert rm.review(req(), acct, mkt(), {}, 2) == (None, "duplicate order")
    kill = tmp_path / "KILL"
    r2 = RiskManager(RiskConfig.load(), kill)
    assert r2.review(req(), acct, mkt(), {}, 2)[0]
    kill.touch()
    assert r2.review(req("b"), acct, mkt(), {}, 2)[0] is None
    rm.halt("test")
    rm.start_session()
    assert rm.killed()  # a new session does not clear a halt


def test_news_blackout(acct):
    rm = RiskManager(RiskConfig.load(blackouts_ct=["2027-01-13 07:25/07:40"]))
    from atom8n.calendar import slot
    m = mkt(slot=slot(7, 30), date="2027-01-13")
    assert rm.review(req(), acct, m, {}, 2) == (None, "news blackout")
    assert rm.review(req(), acct, replace(m, date="2027-01-14"), {}, 2)[0]


def test_session_limits(rm, acct):
    for _ in range(3):
        rm.on_exit(-10)
    assert rm.review(req(), acct, mkt(), {}, 2)[1] == "consecutive loss limit"
    rm.start_session()
    for _ in range(4):
        rm.on_entry()
    assert rm.review(req(), acct, mkt(), {}, 2)[1] == "trade count limit"


def test_joint_nq_mnq_exposure(acct):
    rm = RiskManager(RiskConfig.load(max_concurrent_positions=5, max_risk_per_trade=1e6, risk_fraction_of_buffer=0.5))
    ok, _ = rm.review(req(stop=19999.0), acct, mkt(), {"NQ": 1}, 0)
    assert ok and ok.qty == 10  # 1 NQ already uses 10 of the 20-micro cap
    assert rm.review(req("b", root="NQ", stop=19999.0), acct, mkt(), {"NQ": 1, "MNQ": 5}, 0)[0] is None


@settings(max_examples=300, deadline=None)
@given(st.floats(48001, 53000), st.floats(1, 500), st.floats(0, 10), st.floats(0, 0.08), st.sampled_from(["NQ", "MNQ"]))
def test_size_never_risks_more_than_allowed(balance, stop, cost, atr, root):
    a = Account(RuleSet.load())
    a.balance = a.day_start = balance
    c = RiskConfig.load()
    q = RiskManager(c).size(a, root, stop, cost, atr)
    lost = q * (stop + cost) * (20 if root == "NQ" else 2)
    assert lost <= min(c.max_risk_per_trade, c.risk_fraction_of_buffer * a.buffer) + 1e-6
    assert q * (10 if root == "NQ" else 1) <= 20


def test_config_validation():
    with pytest.raises(ConfigError):
        RiskConfig.load(risk_fraction_of_buffer=2)
    with pytest.raises(ConfigError):
        RiskConfig.load(flatten_time_ct="15:50")
    with pytest.raises(ConfigError):
        RuleSet.load().override(nonsense=1)


def test_oms_is_idempotent_and_survives_restart(rm, acct, tmp_path):
    db = tmp_path / "s.db"
    b = broker(rm)
    m = OrderManager(b, rm, OrderStore(db))
    ok, _ = rm.review(req(), acct, mkt(), {}, 2)
    assert m.submit(req(), ok) and not m.submit(req(), ok)
    m.on_fills(b.on_bar(5, 20000, 20005, 19990, 20001))
    assert m.reconcile()
    again = OrderManager(broker(RiskManager(RiskConfig.load())), RiskManager(RiskConfig.load()), OrderStore(db))
    assert not again.submit(req(), ok)  # remembered across the restart
    assert not again.reconcile() and again.risk.killed()  # fresh broker is flat, books are not: halt


def test_connection_loss_marks_unknown_and_halts(rm, acct):
    b = broker(rm)
    b.connected = False
    m = OrderManager(b, rm, OrderStore())
    ok, _ = rm.review(req(), acct, mkt(), {}, 2)
    assert not m.submit(req(), ok)
    assert m.store.state("a") == "UNKNOWN" and rm.killed()


def test_ninjatrader_adapter_is_sim_only_and_formats_documented_lines(rm, acct, tmp_path):
    with pytest.raises(PermissionError):
        NinjaTraderFileBroker(tmp_path, "LUCID-123", "MNQ 03-27", rm)
    ok, _ = rm.review(req(kind=1, price=20010.0, stop=19960.0), acct, mkt(), {}, 2)
    line = NinjaTraderFileBroker.place_line("Sim101", "MNQ 03-27", "id1", ok)
    assert line == f"PLACE;Sim101;MNQ 03-27;BUY;{ok.qty};STOPMARKET;;20010.00;DAY;;id1;;"
    assert line.count(";") == 12
    n = NinjaTraderFileBroker(tmp_path, "Sim101", "MNQ 03-27", rm)
    assert not n.healthy()
    assert not OrderManager(n, rm, OrderStore()).reconcile()
