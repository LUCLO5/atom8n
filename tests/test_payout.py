"""The payout simulator against a plain, separately written account, for both products."""

import numpy as np
import pytest

from atom8n.montecarlo import DayTable
from atom8n.payout import PRODUCTS, Policy, simulate, summary
from atom8n.rules import RuleSet


def random_table(seed, n=80, K=2, win=0.45):
    g = np.random.default_rng(seed)
    risk = np.round(g.uniform(30, 160, (n, K)) * 4) / 4
    r = np.where(g.random((n, K)) < win, g.uniform(0.3, 3.0, (n, K)), -1.0)
    gross, cost = r * risk, np.full((n, K), 2.5)
    mae = np.where(r < 0, risk + 1, g.uniform(0, 1, (n, K)) * risk)
    skip = g.random((n, K)) < 0.35
    for a in (risk, gross, mae, cost):
        a[skip] = np.nan
    return DayTable(risk, gross - cost, mae, cost, np.ones(n), gross)


def reference(t, days, rules, qty):
    """Deliberately simple: one path, one rule per line."""
    R = lambda k: rules[k]  # noqa: E731
    out = dict(pass_day=-1, first_pay=-1, breached=False, lapsed=False, n_pay=0, cash=0.0)
    funded = not rules.raw["has_evaluation"]

    def fresh():
        return dict(bal=50000.0, peak=50000.0, floor=48000.0, dll=1200.0, scaled=False, cyc=0.0, best=0.0, days=0)

    a, last = fresh(), -1
    for d, i in enumerate(days):
        start, locked, won, traded = a["bal"], False, False, False
        for k in range(t.risk.shape[1]):
            if np.isnan(t.risk[i, k]) or locked:
                continue
            traded = True
            pnl, low = t.net[i, k] * 2 * qty, a["bal"] - t.mae[i, k] * 2 * qty
            if low <= a["floor"] or a["bal"] + pnl <= a["floor"]:
                return out | dict(breached=True)
            if start - low >= a["dll"]:
                pnl, locked = min(pnl, -(a["dll"] - (start - a["bal"]))), True
            a["bal"] += pnl
            if not funded and a["bal"] >= 53000:
                won = locked = True
        if traded:
            last = d
        if d - last >= 21:
            return out | dict(lapsed=True)
        a["peak"] = max(a["peak"], a["bal"])
        a["floor"] = max(a["floor"], min(a["peak"] - 2000, 50100))
        if a["peak"] > 52100:
            a["dll"] = max(a["dll"] if a["scaled"] else 0, 0.6 * (a["peak"] - 50000))
            a["scaled"] = True
        if won:
            out["pass_day"], funded, a = d + 1, True, fresh()
            continue
        if not funded:
            continue
        gain = a["bal"] - start
        a["cyc"] += gain
        a["best"] = max(a["best"], gain)
        a["days"] += traded
        goal = R("payout_goals")[min(out["n_pay"], 1)]
        room = a["bal"] - (R("payout_buffer_balance") or a["floor"])
        amt = min(R("payout_caps")[min(out["n_pay"], len(R("payout_caps")) - 1)], room)
        share = R("consistency_funded") * a["cyc"]
        steady = a["best"] < share if R("consistency_strict") else a["best"] <= share + 1e-9
        if a["cyc"] >= goal and steady and a["days"] >= R("min_trading_days") and amt >= 500:
            a["bal"] -= amt
            out["cash"] += 0.9 * amt
            out["n_pay"] += 1
            if out["first_pay"] < 0:
                out["first_pay"] = d + 1
            a["cyc"] = a["best"] = 0.0
            a["days"] = 0
            if out["n_pay"] == 5:
                return out
    return out


@pytest.mark.parametrize("product", PRODUCTS)
@pytest.mark.parametrize("seed", range(5))
def test_matches_reference(product, seed):
    rules = RuleSet.load(PRODUCTS[product])
    qty = [1, 1, 2, 3, 5][seed]
    t = random_table(seed, win=[0.45, 0.5, 0.5, 0.55, 0.6][seed])
    idx = np.random.default_rng(seed + 50).integers(0, 80, (60, 400))
    r = simulate(t, idx, rules, Policy("x", contracts=qty))
    for p in range(60):
        want = reference(t, idx[p], rules, qty)
        for k, v in want.items():
            assert r[k][p] == pytest.approx(v), (k, p)


def test_reference_cases_cover_every_outcome():
    seen = {"payout": 0, "breach": 0, "pass": 0, "all_five": 0}
    for product in PRODUCTS:
        rules = RuleSet.load(PRODUCTS[product])
        for seed, win in ((1, 0.5), (4, 0.6)):
            r = simulate(random_table(seed, win=win), np.random.default_rng(seed + 50).integers(0, 80, (60, 400)), rules, Policy("x", contracts=1 + seed))
            seen["payout"] += (r["first_pay"] > 0).sum()
            seen["breach"] += r["breached"].sum()
            seen["pass"] += (r["pass_day"] > 0).sum()
            seen["all_five"] += r["done"].sum()
    assert all(v > 0 for v in seen.values()), seen


def flat_days(points, n=60):
    x = np.full((n, 1), float(points))
    return DayTable(np.full((n, 1), 50.0), x, np.zeros((n, 1)), np.zeros((n, 1)), np.ones(n), x)


def run(days, product, **kw):
    t = flat_days(0, len(days))
    t.net[:, 0] = days
    t.mae[:, 0] = np.maximum(0, -np.array(days, float))
    return simulate(t, np.arange(len(days))[None], RuleSet.load(PRODUCTS[product]), Policy("x", contracts=1, **kw))


def test_direct_consistency_and_minimum_days():
    # $310 a day: goal of $3,000 reached on day 10, best day is 10% -> paid on day 10
    assert run([155] * 12, "direct")["first_pay"][0] == 10
    # $620 a day reaches $3,000 on day 5 at exactly 20%, but we require strictly below 20% and 10 days
    assert run([310] * 12, "direct")["first_pay"][0] == 10
    # one $1,000 day needs $5,000 of total profit before 20% is met
    r = run([500] + [100] * 40, "direct")
    assert r["first_pay"][0] == 22 and r["blocked"][0]


def test_pro_needs_the_evaluation_and_then_the_buffer():
    r = run([250] * 40, "pro")  # $500 a day
    assert r["pass_day"][0] == 6
    assert r["first_pay"][0] == 12  # fresh account, $52,600 needed: six more days


def test_inactive_account_is_deleted_and_unfinished_is_not_a_failure():
    t = flat_days(5, 60)
    t.risk[1:, 0] = np.nan
    r = simulate(t, np.arange(60)[None], RuleSet.load(PRODUCTS["direct"]), Policy("x", contracts=1))
    assert r["lapsed"][0] and r["end_day"][0] == 22
    s = summary(run([5] * 60, "direct"), RuleSet.load(PRODUCTS["direct"]))
    assert s["p_open"] == 1 and s["p_fail_before_payout"] == 0


def test_official_simulator_uses_lucids_contract_cap():
    assert Policy("x", contracts=99).size(np.array([10.0]), np.array([1.0]), 2, 40)[0] == 40
    assert Policy("x", risk_dollars=100).size(np.array([500.0]), np.array([1.0]), 2, 40)[0] == 1
