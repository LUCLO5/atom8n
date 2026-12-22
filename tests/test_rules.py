"""LucidPro account edge cases, and the Monte Carlo checked against the reference account."""

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from atom8n.montecarlo import DayTable, run_paths
from atom8n.risk import RiskConfig, RiskManager
from atom8n.rules import Account, Phase, RuleSet, Status


def day(a, pnl, low=0.0):
    a.start_session()
    a.mark(low)
    if a.status is Status.ACTIVE:
        a.realize(pnl)
    if a.status is Status.ACTIVE:
        a.end_session()


def test_starting_state(rules):
    a = Account(rules)
    assert (a.balance, a.floor, a.buffer, a.dll) == (50000, 48000, 2000, 1200)


def test_floor_trails_closing_balance_only(rules):
    a = Account(rules)
    a.start_session()
    a.mark(1500)  # a big open profit must NOT move the floor
    assert a.floor == 48000
    a.realize(500)
    assert a.floor == 48000  # nor does realised profit before the close
    a.end_session()
    assert a.floor == 48500


def test_floor_never_falls_and_locks(rules):
    a = Account(rules, Phase.FUNDED)
    day(a, 1000)
    day(a, -400)
    assert a.floor == 49000
    day(a, 1400)  # 52,000
    assert a.floor == 50000
    day(a, 100)  # 52,100: initial trail balance
    assert a.floor == 50100
    day(a, 900)
    day(a, 900)
    assert a.floor == 50100  # locked for good


def test_touching_the_floor_fails(rules):
    a = Account(rules.override(daily_loss_limit_enabled=False))
    a.start_session()
    assert not a.mark(-1999.99)
    assert a.mark(-2000)
    assert a.status is Status.FAILED


def test_unrealized_breach_is_configurable(rules):
    a = Account(rules.override(mll_counts_unrealized=False, dll_counts_unrealized=False))
    a.start_session()
    assert not a.mark(-5000)
    a.realize(-2000)
    assert a.status is Status.FAILED


def test_daily_limit_is_soft_and_resets(rules):
    a = Account(rules)
    a.start_session()
    assert a.mark(-1200)
    assert a.locked_today and a.status is Status.ACTIVE
    a.realize(-1200)
    a.end_session()
    a.start_session()
    assert not a.locked_today
    assert a.day_loss(a.balance) == 0


def test_scaling_daily_limit(rules):
    a = Account(rules, Phase.FUNDED)
    day(a, 2100)
    assert a.dll == 1200  # exactly at, not above, the initial trail balance
    day(a, 1900)  # peak profit 4,000 -> Lucid's own example: 2,400
    assert a.dll == pytest.approx(2400)
    day(a, -500)
    assert a.dll == pytest.approx(2400)  # never drops


def test_target_passes_on_closed_balance_only(rules):
    a = Account(rules)
    a.start_session()
    a.mark(3500)
    assert a.status is Status.ACTIVE
    a.realize(3000)
    assert a.status is Status.PASSED


def test_payout_rules(rules):
    a = Account(rules, Phase.FUNDED)
    day(a, 2600)
    assert a.payout_available() == 0  # one day is 100% of profit
    for x in (1100, 1100, 1800):
        day(a, x)
    assert sum(a.cycle_days) == 6600 and max(a.cycle_days) / 6600 < 0.40
    assert a.take_payout() == 2000  # first cap
    assert a.balance == 54600 and a.cycle_days == []
    assert a.payout_available() == 0  # needs new cycle profit
    for _ in range(3):
        day(a, 300)
    assert a.take_payout() == 2500  # second cap


def test_payout_never_invades_buffer(rules):
    a = Account(rules, Phase.FUNDED)
    for _ in range(4):
        day(a, 640)
    assert a.balance == 52560 and a.payout_available() == 0  # 460 < 500 minimum


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(st.floats(-900, 900), st.floats(-900, 0)), min_size=1, max_size=60))
def test_floor_properties(days):
    r = RuleSet.load()
    a = Account(r, Phase.FUNDED)
    prev = a.floor
    for pnl, low in days:
        day(a, round(pnl, 2), round(min(low, pnl), 2))
        assert prev <= a.floor <= r["locked_floor"]
        prev = a.floor
        if a.status is Status.ACTIVE:
            assert a.balance > a.floor
        else:
            break


@pytest.mark.parametrize("phase", ["evaluation", "funded"])
@pytest.mark.parametrize("seed", range(6))
def test_monte_carlo_matches_reference_account(rules, phase, seed):
    """Same trades, one path at a time: the vectorised simulator and the state machine must agree."""
    rng = np.random.default_rng(seed)
    n, K = 60, 3
    risk = np.round(rng.uniform(20, 120, (n, K)) * 4) / 4
    r = rng.choice([-1.0, 2.2], (n, K), p=[0.62, 0.38]) + 0.12
    cost = np.full((n, K), 2.0)
    gross = r * risk
    mae = np.where(r < 0, risk + 1, rng.uniform(0, 1, (n, K)) * risk)
    drop = rng.random((n, K)) < 0.3
    risk[drop] = np.nan
    for a in (risk, gross, mae, cost):  # pack used slots to the left
        for i in range(n):
            keep = ~drop[i]
            a[i] = np.r_[a[i][keep], np.full(K - keep.sum(), np.nan)]
    t = DayTable(risk, gross - cost, mae, cost, np.ones(n), gross)
    cfg = RiskConfig.load(max_risk_per_trade=500, risk_fraction_of_buffer=0.25, max_daily_loss=900)
    idx = rng.integers(0, n, (40, 120))
    mc = run_paths(t, idx, rules, cfg, "MNQ", phase)
    for p in range(40):
        a = Account(rules, Phase(phase))
        m = RiskManager(cfg)
        days = 120
        for d in range(120):
            i = idx[p, d]
            a.start_session()
            m.start_session()
            for k in range(K):
                if np.isnan(risk[i, k]):
                    break
                if a.locked_today or a.buffer < cfg.min_buffer or a.day_loss(a.balance) >= cfg.max_daily_loss:
                    continue
                if m.losses_in_row >= cfg.max_consecutive_losses:
                    continue
                q = m.size(a, "MNQ", risk[i, k], cost[i, k], 0.0)
                if q < 1:
                    continue
                m.on_entry()
                if a.mark(-mae[i, k] * 2 * q):
                    if a.status is Status.FAILED:
                        break
                    a.balance = min(a.balance + t.net[i, k] * 2 * q, a.day_start - a.dll)
                    continue
                pnl = t.net[i, k] * 2 * q
                m.on_exit(pnl)
                a.realize(pnl)
                if a.status is not Status.ACTIVE:
                    break
            if a.status is not Status.ACTIVE:
                days = d + 1
                break
            a.end_session()
            if phase == "funded":
                a.take_payout()
        assert mc["failed"][p] == (a.status is Status.FAILED)
        assert mc["passed"][p] == (a.status is Status.PASSED)
        assert mc["days"][p] == days
        assert mc["n_paid"][p] == len(a.payouts)
        if a.status is not Status.FAILED:
            assert mc["balance"][p] == pytest.approx(a.balance)
