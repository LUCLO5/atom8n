"""Protocol v2 strategies: no look-ahead, same trades in both simulators, honest registration."""

import json
import warnings
from pathlib import Path

import numpy as np
import pytest

from atom8n.calendar import RTH_CLOSE, RTH_OPEN, slot
from atom8n.config import load_yaml
from atom8n.data import synthetic
from atom8n.engine import Engine, Sleeve
from atom8n.features import Features
from atom8n.kernel import simulate
from atom8n.risk import RiskConfig
from atom8n.rules import RuleSet
from atom8n.strategies import LIBRARY, LIBRARY2, LIBRARY3, REGISTRY
from atom8n.strategies.bars import Bars, bars
from atom8n.strategies.library2 import hmm_high_vol

ROOT = Path(__file__).resolve().parents[1]
LEARNERS = {"hmm_regime", "ridge_day", "ridge_hour"}


def params(st):
    c = [st.configs()[0], st.configs()[-1]]
    return [{**p, "first": 120} for p in c] if st.name in LEARNERS else c


@pytest.fixture(scope="module")
def market2():
    s = synthetic(210, seed=21)
    # a volatility cycle, so regime rules have something to react to
    return s, Features(s)


@pytest.mark.parametrize("st", [*LIBRARY2, *LIBRARY3], ids=lambda s: s.name)
def test_no_look_ahead(market2, st):
    s, f = market2
    rng = np.random.default_rng(9)
    points = [(int(r), int(t)) for r, t in zip(rng.integers(130, len(s), 3), rng.integers(RTH_OPEN, RTH_CLOSE, 3))] + [(150, slot(3, 10)), (171, slot(23, 7))]
    for p in params(st):
        sig = st.generate(s, f, p)
        x = sig.intents
        own = [(int(q["row"]), int(q["slot"])) for q in x[x["row"] > 130][:2]]
        before = [(r, t - 1) for r, t in own[:1]]
        for row, now in points + own + before:
            cut = s.truncate(row, now)
            y = st.generate(cut, Features(cut), p).intents
            a = x[(x["row"] < row) | ((x["row"] == row) & (x["slot"] <= now))]
            b = y[(y["row"] < row) | (y["slot"] <= now)]
            assert len(a) == len(b), (st.name, row, now)
            for col in x.dtype.names:
                assert np.allclose(a[col].astype(float), b[col].astype(float), equal_nan=True, rtol=1e-7), (col, row, now)


@pytest.mark.parametrize("st", [*LIBRARY2, *LIBRARY3], ids=lambda s: s.name)
def test_both_simulators_agree_and_rules_hold(market2, st):
    s, f = market2
    r = RuleSet.load().override(max_loss_limit=1e9, daily_loss_limit_enabled=False, profit_target=1e9, locked_floor=1e9)
    c = RiskConfig.load(max_daily_loss=1e9, max_consecutive_losses=99, max_trades_per_session=99, no_new_entries_after_ct="15:39")
    for p in params(st):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            k = simulate(s, st.generate(s, f, p), st.max_trades)
        e = Engine(s, [Sleeve(st, p)], r, c, fixed_qty=1).run(np.arange(1, len(s)))
        assert [(int(x["row"]), int(x["in_slot"]), int(x["out_slot"]), float(x["entry"]), float(x["exit"])) for x in k] == \
               [(x["row"], x["in_slot"], x["out_slot"], x["entry"], x["exit"]) for x in e.trades]
        if len(k):
            assert (k["risk"] > 0).all() and k["out_slot"].max() < slot(15, 45)
            assert np.bincount(k["row"]).max() <= st.max_trades


def test_registry_matches_code_and_budget():
    reg = json.loads((ROOT / "research" / "registry_v2.json").read_text())
    assert {s["name"]: s["grid"] for s in reg["strategies"]} == {s.name: s.grid for s in LIBRARY2}
    b = load_yaml("protocol_v2.yaml")["budget"]
    assert reg["configurations"] == sum(len(s.configs()) for s in LIBRARY2) <= b["max_configs"]
    assert b["prior_configs"] == sum(len(s.configs()) for s in LIBRARY)
    for s in LIBRARY2:
        assert s.rationale and s.entry and s.exits and s.regime and s.source and s.family
    assert len(REGISTRY) == len(LIBRARY) + len(LIBRARY2) + len(LIBRARY3)


def test_gates_were_not_loosened():
    a, b = load_yaml("protocol.yaml"), load_yaml("protocol_v2.yaml")
    assert a["gates"] == b["gates"] and a["partitions"] == b["partitions"]


def test_indicators_on_known_series():
    s = synthetic(30, seed=1)
    up = np.linspace(100, 200, 30 * 1380).reshape(30, 1380)
    for a in (s.o, s.h, s.l, s.c):
        a[:] = up
    b = Bars(Features(s), 15)
    assert b.rsi(14)[-1] > 99.9 and b.efficiency(10)[-1] == pytest.approx(1)
    assert b.adx(14)[1][-1] > b.adx(14)[2][-1]
    sl, fit, sd = b.slope(10)
    assert sl[20] > 0 and fit[20] == pytest.approx(b.c[20]) and sd[20] == pytest.approx(0, abs=1e-5)
    assert np.nanmax(np.abs(b.relvol()[25] - s.v[25, RTH_OPEN : RTH_CLOSE].reshape(26, 15).sum(1) /
                            s.v[5:25, RTH_OPEN : RTH_CLOSE].reshape(20, 26, 15).sum(2).mean(0))) < 1e-9


def test_hmm_finds_the_high_volatility_state():
    rng = np.random.default_rng(0)
    state = np.repeat([0, 1] * 6, 60)
    p = hmm_high_vol(rng.normal(np.where(state, 1.0, -1.0), 0.4), 240, 63, 500)
    ok = ~np.isnan(p)
    assert ((p[ok] > 0.5) == (state[ok] == 1)).mean() > 0.9


def test_bar_cache_is_per_dataset():
    a, b = Features(synthetic(5, seed=1)), Features(synthetic(5, seed=2))
    assert bars(a, 5) is bars(a, 5) and not np.array_equal(bars(a, 5).c, bars(b, 5).c)
