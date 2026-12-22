"""Safeguards of SAFETY and the vault. Synthetic bars or saved results only; no strategy experiment runs here."""

import datetime as dt
import json
import os
import shutil
from dataclasses import replace

import numpy as np
import pytest
import yaml

from atom8n import holdout
from atom8n.config import ROOT, load_yaml
from atom8n.data import synthetic
from atom8n.features import Features
from atom8n.strategies import REGISTRY
from atom8n.vault import (
    champions,
    dashboard,
    datasets,
    forward,
    lineage,
    mutate,
    oneshot,
    prospective,
    rank,
    safety,
    snapshot,
    trials,
)
from atom8n.vault import round as rounds
from atom8n.vault.lab import Lab
from atom8n.vault.measure import Bench, effective_n, measure
from atom8n.vault.snapshot import IntegrityError
from atom8n.vault.store import Events, HistoryError

GOOD = [{"name": "any gate", "value": 1, "limit": 0, "ok": True}]
BENCH = {"years": [2013, 2013], "reference_price": 28000.0, "seed": 1, "horizon_days": 60, "block_days": 5, "paths": 50}


@pytest.fixture(scope="module")
def sessions():
    s = synthetic(260, seed=5, drift=0.02)
    s = replace(s, dates=np.busday_offset(np.datetime64("2013-01-02"), np.arange(260)))  # inside the development years
    return s, Features(s)


@pytest.fixture
def vault(tmp_path):
    """A vault of its own, with the real SAFETY copied beside it."""
    safe = tmp_path / "SAFETY"
    shutil.copytree(safety.SAFETY, safe, ignore=shutil.ignore_patterns("__pycache__"))
    v = rounds.Vault(events=tmp_path / "events.jsonl", ledger=tmp_path / "ledger.jsonl", challengers=tmp_path / "challengers", champions=tmp_path / "champions",
                     rounds=tmp_path / "rounds", population=tmp_path / "population.json", safe=safe, live=False)
    v.cfg = {**v.cfg, "measure": {"contracts": 1, "paths": 200, "history_draws": 20, "paths_per_history": 10}}
    datasets.register(v.ev(), "dev", datasets.DEVELOPMENT, "2013-01-01", "2018-12-31", False)
    datasets.register(v.ev(), "sealed", datasets.SEALED, "2023-01-01", "2026-12-18", True)
    datasets.register(v.ev(), "old", datasets.INDEPENDENT, "2010-06-06", "2012-12-31", True)
    return v


@pytest.fixture
def lab(sessions, vault):
    s, f = sessions
    rows = np.arange(60, 260)
    b = Bench(s, f, rows, np.arange(1, 160), 1, 28000.0, 60, 5, vault.cfg["measure"])
    folds = {"2013": (np.arange(30, 60), np.arange(60, 160)), "2014": (np.arange(60, 160), np.arange(160, 260))}
    proto = load_yaml("protocol_v3.yaml")
    proto = {**proto, "budget": {**proto["budget"], "bootstrap": 100, "random_benchmark": 10}}
    rng = np.random.default_rng(3)
    return Lab(s, f, b, folds, proto, {"a": rng.normal(0, 1, 200), "b": rng.normal(0, 1, 200)}, rng.normal(0, 1, (200, 6)), "synthetic")


def candidate(lab, name, params, vault):
    t = lineage.resolve(f"library:{name}", {}, params).trades(lab.s, lab.f)
    m = measure(lab.bench, t)
    return m | {"title": name, "kind": "library", "setting": params, "schedule": {"2013": params, "2014": params}, "experiment": "TEST", "neighbours": 1.0, "random_direction_p": 0.5}, lab.bench.daily_r(t[np.isin(t["row"], lab.bench.rows)])


@pytest.fixture
def ready(vault, lab):
    """A population on record, two registered challengers and a plan."""
    pop, daily = {}, {}
    for n in ("trend_vote", "multi_horizon", "ma_trend"):
        pop[n], daily[n] = candidate(lab, n, REGISTRY[n].configs()[0], vault)
        lab.walk_forwards[n] = daily[n]
    days = {str(d): i for i, d in enumerate(lab.s.dates[lab.bench.rows])}
    rounds.regate(pop, daily, lab, 100, vault.cfg)
    rounds.save(vault, "ROUND-TEST-0", 100, pop, {}, daily, days, {})
    for i, (parent, grid) in enumerate([("safety:trend_committee_original", {"target_r": [2.0, 3.0]}), ("safety:multi_horizon_original", {"exit_at": ["12:00"]})]):
        lineage.create(f"child_{i}", parent, grid, "because", "better", "a change", f"EXP-T{i}", 1, 4, {}, None, vault.challengers, vault.safe)
    plan = vault.rounds / "ROUND-T1.yaml"
    plan.parent.mkdir()
    plan.write_text(yaml.safe_dump({"round": "ROUND-T1", "challengers": ["child_0", "child_1"], "trial_budget": 5, "max_minutes": 5, "datasets": ["dev"], "ranking_rule": vault.rule_hash()}))
    return plan


def quiet(_):
    pass


# ---- SAFETY ---------------------------------------------------------------------------------------------------
def test_all_four_snapshots_are_unchanged_and_still_run():
    out = safety.verify()
    assert set(out) == set(safety.IDS)
    assert all(x["checks"]["synthetic"] for x in out.values())


@pytest.mark.parametrize("slot", [0, 3])
@pytest.mark.parametrize("how", ["edit code", "edit setting", "edit cost", "delete file", "delete folder", "add file", "swap lock"])
def test_any_change_to_safety_stops_research(vault, ready, how, slot):
    d = vault.safe / safety.IDS[slot]
    if how == "edit code":
        p = d / "src/atom8n/kernel.py"
        p.write_text(p.read_text() + "\n")
    elif how == "edit setting":
        (d / "strategy.json").write_text((d / "strategy.json").read_text().replace('"votes": 5', '"votes": 4').replace('"slow": 55', '"slow": 34'))
    elif how == "edit cost":
        (d / "configs/costs.yaml").write_text("{}")
    elif how == "delete file":
        (d / "MANIFEST.json").unlink()
    elif how == "delete folder":
        shutil.rmtree(d)
    elif how == "add file":
        (d / "src/atom8n/extra.py").write_text("")
    else:
        (vault.safe / "LOCK.json").write_text((vault.safe / "LOCK.json").read_text().replace("owner", "someone"))
    with pytest.raises(IntegrityError):
        rounds.run(ready, vault, log=quiet)
    assert not vault.ev().of("ROUND_STARTED") and not vault.ledger.exists()


def test_shared_code_and_settings_cannot_reach_a_snapshot(sessions, monkeypatch, tmp_path):
    s, f = sessions
    line = lineage.from_snapshot("x", safety.SAFETY / "trend_committee_original")
    before = line.trades(s, f)
    assert len(before)
    import atom8n.features as live_features
    import atom8n.kernel as live_kernel
    import atom8n.strategies.library2 as live_library

    monkeypatch.setattr(live_library, "at_time", lambda *a, **k: 1 / 0)
    monkeypatch.setattr(live_features.Features, "daily_ma", lambda self, n: self.prev_close * 0)
    monkeypatch.setattr(live_kernel, "_trade", lambda *a, **k: None)
    monkeypatch.setenv("ATOM8N_CONFIG_DIR", str(tmp_path))  # an empty settings folder
    again = lineage.from_snapshot("x", safety.SAFETY / "trend_committee_original").trades(s, f)
    assert (before == again).all()
    assert snapshot.reproduce(safety.SAFETY / "trend_committee_original")["synthetic"]


def test_snapshot_modules_come_from_the_snapshot():
    for i in safety.IDS:
        m = snapshot.load(safety.SAFETY / i)
        for sub in ("kernel", "features", "payout", "costs", "strategies"):
            assert f"SAFETY/{i}/" in getattr(m, sub).__file__
        assert f"SAFETY/{i}/" in str(m.config.CONFIG_DIR)


@pytest.mark.skipif(not (ROOT / "data" / "sessions.npz").exists(), reason="needs the licensed data")
def test_published_results_are_rebuilt_from_the_snapshots():
    out = safety.verify(data=ROOT / "data" / "sessions.npz")
    assert all(all(x["checks"].values()) for x in out.values())
    assert [len(x["checks"]) for x in out.values()] == [5, 5, 5, 2]  # slot 4 rebuilds its trades; EXP-507 itself is not repeated


def test_slots_1_to_3_are_the_ones_first_locked():
    first = {"trend_committee_original": "f67c830b6cd2eb8425b2f4b9b7a134a8234a1821a6a9f2fb06cbffb3d952b427",
             "trend_committee_capped_2r": "cb46216a34ed11b8075c7e52d7216cc76b0e0bef2370a7cfa019bf17e1e7f0a3",
             "multi_horizon_original": "e759f3ac1b3aafb06d76ba04800e5a09008114211428cf70474e21fa551d6729"}
    assert safety.IDS == (*first, "moving_average_8_55")
    for i, d in first.items():
        assert snapshot.digest(snapshot.files(safety.SAFETY / i)) == safety.DIGESTS[i] == d


def test_a_rewritten_lock_cannot_swap_a_snapshot(vault):
    """Even with a matching lock hash, each slot's own digest is pinned."""
    p = vault.safe / "moving_average_8_55" / "strategy.json"
    p.write_text(p.read_text().replace('"slow": 55', '"slow": 34'))
    x = json.loads((vault.safe / "LOCK.json").read_text())
    tree = snapshot.files(p.parent)
    x["snapshots"]["moving_average_8_55"] |= {"files": tree, "digest": snapshot.digest(tree)}
    (vault.safe / "LOCK.json").write_text(json.dumps(x))
    with pytest.raises(IntegrityError, match="pinned"):
        safety.verify(vault.safe, snapshot.sha((vault.safe / "LOCK.json").read_bytes()), run=False)


def test_slot_4_is_exp_507_and_says_what_is_missing():
    d = safety.SAFETY / "moving_average_8_55"
    m, spec = safety.manifest("moving_average_8_55"), yaml.safe_load((d / "results/EXP-507.yaml").read_text())
    assert (d / "results/EXP-507.json").read_bytes() == (ROOT / "research/results/EXP-507.json").read_bytes()
    assert m["frozen_params"] == spec["setting"]["params"] == {"fast": 8, "slow": 55, "stop_atr": 0.25} and m["source_commit"].startswith("f23bfb1")
    assert all(m["matched_with_exp507"].values()) and len(m["matched_with_exp507"]) == 9
    for name, h in spec["simulator"]["modules_sha256"].items():
        assert snapshot.sha((d / "src/atom8n" / name).read_bytes()) == h
    assert snapshot.sha((d / "configs/costs.yaml").read_bytes()) == spec["costs"]["file_sha256"]
    said = " ".join(m["known_weaknesses"])
    assert "selected using 2019-2022" in said and "negative without its best 5%" in said and "luck tests are unavailable" in said
    assert m["statistics"]["deflated_sharpe"] is None and m["simulated_account"]["pro"]["history_range_90"]["net"]
    assert "moving_average_8_55" not in champions.everything(Events())


def test_slot_4_payout_code_runs_and_matches_the_live_method(sessions, tmp_path):
    """Synthetic bars only. EXP-507 itself is not repeated."""
    s, f = sessions
    s = replace(s, dates=np.busday_offset(np.datetime64("2017-01-03"), np.arange(len(s))))
    np.savez(tmp_path / "s.npz", **{k: getattr(s, k) for k in ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")})
    got = snapshot.reproduce(safety.SAFETY / "moving_average_8_55", "--emit", "--payout", "--data", str(tmp_path / "s.npz"))
    rows = np.flatnonzero(s.tradable)
    b = Bench(s, Features(s), rows, rows, 20261223, 28000.0, 750, 5, load_yaml("vault.yaml")["measure"])
    t = lineage.from_snapshot("x", safety.SAFETY / "moving_average_8_55").trades(s, f)
    from atom8n.vault.measure import account

    assert len(got["frozen_trades"]) == len(t) > 30
    assert got["exp507_accounts"]["pro"] == json.loads(json.dumps(account(b, b.tables(t), "pro")))


def test_slot_4_gate_verdicts_follow_the_frozen_thresholds():
    x = json.loads((ROOT / "research/results/EXP-508.json").read_text())
    p, sid = load_yaml("protocol_v3.yaml")["gates"], "moving_average_8_55"
    s, y = p["statistical"], p["payout"]
    want = [(">", s["mean_net_r_ci95_low_above"]), (">=", s["profit_factor_min"]), (">", s["adverse_cost_mean_r_above"]), (">=", s["deflated_sharpe_min"]), ("<=", s["spa_p_max"]), (">=", s["positive_year_share_min"]),
            (">", s["worst_regime_mean_r_above"]), (">=", s["neighbour_positive_share_min"]), ("<=", s["random_direction_p_max"]), (">", s["mean_r_without_best_5pct_above"]),
            (">=", y["p_payout_min"]), ("<=", y["p_fail_before_payout_max"]), (">=", y["adverse_p_payout_min"]), (">=", y["p_payout_over_no_edge_min"]), (">", y["half_edge_expected_net_above"]), (">", 0)]
    for prod, gs in x["gates"].items():
        assert [(g["limit"], g["ok"]) for g in gs] == [(lim, oneshot.OPS[op](g["value"], lim)) for g, (op, lim) in zip(gs, want, strict=True)]
        pay = json.loads((ROOT / "research/results/EXP-507.json").read_text())["accounts"][prod]
        assert gs[10]["value"] == pay["p_payout"] and gs[11]["value"] == pay["p_lost"] and gs[15]["value"] == pay["net_90"][0]  # read, not simulated again
    assert x["snapshot_sha256"] == safety.DIGESTS[sid] and x["trials"] == 440 and not x["promoted"] and not any(x["all_met"].values())


def test_slot_4_cannot_be_promoted_on_its_gates(vault):
    x = json.loads((ROOT / "research/results/EXP-508.json").read_text())
    line = lineage.from_snapshot("moving_average_8_55", vault.safe / "moving_average_8_55")
    for prod in ("pro", "direct"):
        with pytest.raises(champions.NotQualified, match="deflated Sharpe"):
            champions.freeze(vault.ev(), line, {}, {}, prod, x["gates"][prod], {}, 3, BENCH, vault.champions)
    with pytest.raises(champions.NotQualified, match="already has a protected snapshot"):  # and not even with every gate met
        champions.freeze(vault.ev(), line, {}, {}, "direct", GOOD, {}, 3, BENCH, vault.champions)


def test_dashboard_keeps_slot_4_apart_from_the_ranked_family(tmp_path):
    assert dashboard.own_gates("moving_average_8_55")["experiment"] == "EXP-508"
    assert dashboard.own_gates("moving_average_8_55", tmp_path) is None and dashboard.own_gates("multi_horizon_original") is None
    text = dashboard.build(check=safety.verify(run=False))
    line = next(x for x in text.splitlines() if x.startswith("- **Moving-average trend 8/55:**"))
    assert "deflated Sharpe" in line and "best 5%" in line and "EXP-508" in line and "sequence of other settings" in line
    ranked = json.loads(rounds.POPULATION.read_text())["candidates"]
    assert "moving_average_8_55" not in ranked and ranked["ma_trend"]["experiment"] == "EXP-300"


def test_eligibility_report_matches_the_implementation():
    from atom8n.vault.lab import gates as judge

    x = json.loads((ROOT / "reports/eligibility.json").read_text())
    pop = json.loads(rounds.POPULATION.read_text())["candidates"]
    c = pop["trend_vote"]
    code = [g["name"] for g in judge(c, load_yaml("protocol_v3.yaml"), 0.0, 1.0, 1.0, 1.0, 0.0)["pro"]]  # the gate list the code really applies
    assert len(code) == x["gates_per_account"] == 16
    saved = [pop[k]["gates"] for k in ("trend_vote", "vote_bounded", "multi_horizon")] + [json.loads((ROOT / "research/results/EXP-508.json").read_text())["gates"]]
    for slot, gs, sid in zip(x["slots"], saved, safety.IDS, strict=True):
        assert slot["id"] == sid and slot["digest"] == safety.DIGESTS[sid] and slot["gates"] == gs and not slot["independent"]
        for p in ("pro", "direct"):
            assert [g["name"] for g in gs[p]] == code and slot["missed"][p] == [g["name"] for g in gs[p] if not g["ok"]] and slot["missed"][p]
    assert [(len(s["missed"]["pro"]), len(s["missed"]["direct"])) for s in x["slots"]] == [(4, 1), (5, 3), (7, 7), (5, 2)]
    assert x["eligible"] == 0 == len(champions.current(Events())) and x["missed"] == 34 and x["trials_now"] == trials.count(Events()) == 440


def test_the_safety_index_is_outside_every_snapshot(vault):
    listed = {f"{s}/{f}" for s, e in json.loads((safety.SAFETY / "LOCK.json").read_text())["snapshots"].items() for f in e["files"]}
    assert "README.md" not in listed and all("/" in f for f in listed)
    (vault.safe / "README.md").write_text("changed")
    assert set(safety.verify(vault.safe, run=False)) == set(safety.IDS)
    assert "EXP-508" in (safety.SAFETY / "README.md").read_text()


def test_vault_code_refuses_to_write_inside_safety(vault):
    with pytest.raises(IntegrityError):
        safety.guard(safety.SAFETY / "trend_committee_original" / "strategy.json")
    with pytest.raises(IntegrityError):
        lineage.create("new", "safety:trend_committee_original", {"target_r": [2.0]}, "h", "e", "c", "E", 1, 4, {}, None, safety.SAFETY)


# ---- challengers ----------------------------------------------------------------------------------------------
def test_challengers_cannot_overwrite_a_parent_or_each_other(vault):
    def make(cid, grid, parent="safety:trend_committee_original", **k):
        return lineage.create(cid, parent, grid, "h", "e", "c", "E", 1, 4, {}, None, vault.challengers, vault.safe, **k)

    before = snapshot.files(vault.safe)
    for taken in (*safety.IDS, "trend_vote", "../SAFETY/x"):
        with pytest.raises(FileExistsError):
            make(taken, {"target_r": [2.0]})
    make("kid", {"target_r": [2.0, 3.0]})
    with pytest.raises(FileExistsError, match="already exists"):
        make("kid", {"target_r": [4.0]})
    with pytest.raises(FileExistsError, match="repeats kid"):
        make("copycat", {"target_r": [3.0, 2.0]})
    with pytest.raises(ValueError, match="at most 4"):
        make("wide", {"target_r": [1.0, 2.0, 3.0, 4.0, 5.0]})
    assert snapshot.files(vault.safe) == before


def test_a_change_leaves_the_parent_signals_alone_and_sees_no_future(sessions):
    s, f = sessions
    line = lineage.from_snapshot("x", safety.SAFETY / "multi_horizon_original")
    base = line.signals(s, f).intents.copy()
    grid = {"target_r": 2.0, "stop_scale": 0.75, "trail_r": 1.0, "exit_at": "13:00", "vol_max": 0.8, "vol_min": 0.1, "with_trend": 50, "gap_max": 1.5}
    assert set(grid) == set(mutate.OPS)
    for op, v in grid.items():
        full = mutate.apply(line.signals(s, f), s, f, {op: v}).intents
        assert (line.signals(s, f).intents == base).all() or np.array_equal(line.signals(s, f).intents["price"], base["price"])
        fired = full[full["row"] > 120]
        assert len(fired), op
        for q in fired[:: max(1, len(fired) // 4)]:
            cut = s.truncate(int(q["row"]), int(q["slot"]))
            cf = Features(cut)
            again = mutate.apply(REGISTRY["multi_horizon"].generate(cut, cf, line.base_params), cut, cf, {op: v}).intents
            mine = again[(again["row"] == q["row"]) & (again["slot"] == q["slot"])]
            assert len(mine) == 1, op
            for col in full.dtype.names:
                assert np.allclose(float(mine[0][col]), float(q[col]), equal_nan=True), (op, col)


# ---- a whole round on synthetic bars -------------------------------------------------------------------------
def test_one_round_runs_records_everything_and_stops(vault, lab, ready):
    before = snapshot.files(vault.safe)
    rng_state = trials.count(vault.ev(), vault.ledger)
    out = rounds.run(ready, vault, lab, quiet)
    assert out["settings"] == 3 and out["trials_after"] == rng_state + 3 == trials.count(vault.ev(), vault.ledger)
    assert not out["frozen"]  # synthetic noise must not make a champion
    names = [r["event"] for r in vault.ev().rows]
    assert names.count("ROUND_FINISHED") == 1 and names.count("RANKED") == 2
    for c in ("child_0", "child_1"):
        r = lineage.load_result(c, vault.challengers)
        assert r["against_parent"]["pro"]["p_value"] <= 1 and r["same_period_parent"]["history"]["trades"]
    pop = json.loads(vault.population.read_text())
    ranked = set(pop["ranking"]["pro"]["active"]) | set(pop["ranking"]["pro"]["archived"])
    assert ranked == set(pop["candidates"]) == {"trend_vote", "multi_horizon", "ma_trend", "child_0", "child_1"}  # archived, never deleted
    assert snapshot.files(vault.safe) == before
    assert {r["parent"] for r in trials.rows(vault.ledger)} == {"safety:trend_committee_original", "safety:multi_horizon_original"}
    assert trials.by_family(vault.ledger) == {"trend_committee_original": 2, "multi_horizon_original": 1}
    with pytest.raises(rounds.LimitReached, match="already started"):
        rounds.run(ready, vault, lab, quiet)


def test_a_round_is_reproducible(vault, lab, ready, tmp_path):
    rounds.run(ready, vault, lab, quiet)
    a = lineage.load_result("child_0", vault.challengers)
    line = lineage.resolve(a["parent"], {}, None, vault.challengers, vault.safe)
    grid = mutate.configs(lineage.load_spec("child_0", vault.challengers)["search_space"])
    t, chosen, final = lab.walk(line, grid, [line.trades(lab.s, lab.f, c) for c in grid])
    m = json.loads(json.dumps(measure(lab.bench, t), default=float))
    assert chosen == a["chosen_by_year"] and final == a["final_change"]
    assert m["accounts"] == a["accounts"] and m["history"] == a["history"]


def test_limits_stop_a_round_before_it_spends_anything(vault, lab, ready):
    plan = yaml.safe_load(ready.read_text())
    for change, why in (({"trial_budget": 2}, "over the budget"), ({"challengers": []}, "different challengers"), ({"challengers": ["child_0", "child_0"]}, "different challengers")):
        with pytest.raises(rounds.LimitReached, match=why):
            rounds.limits(vault, plan | change)
    ev = vault.ev()
    for i in range(2):
        ev.add("ROUND_FINISHED", round=f"R{i}", improved=[], frozen=[], trials_before=0, trials_after=0, stopped="")
    with pytest.raises(rounds.LimitReached, match="improved nothing"):
        rounds.limits(vault, plan)
    for i in range(2):
        ev.add("ROUND_FINISHED", round=f"S{i}", improved=["x"], frozen=[], trials_before=0, trials_after=0, stopped="")
    with pytest.raises(rounds.LimitReached, match="most allowed"):
        rounds.limits(vault, plan)


def test_the_ranking_rule_and_parent_are_fixed_before_the_round(vault, ready):
    plan = yaml.safe_load(ready.read_text())
    with pytest.raises(PermissionError, match="changed after this round was planned"):
        rounds.registered(vault, ready, plan | {"ranking_rule": "0" * 16})
    p = vault.challengers / "child_0" / "spec.yaml"
    x = yaml.safe_load(p.read_text())
    x["hashes"]["parent"] = "other"
    p.write_text(yaml.safe_dump(x))
    with pytest.raises(PermissionError, match="parent is not the one"):
        rounds.registered(vault, ready, plan)


# ---- ranking, champions ---------------------------------------------------------------------------------------
def fake(net, ok=False, trades=400, **k):
    a = {"net": net, "net_90": [net - 100, net + 100], "net_adverse": net - 10, "net_half_edge": net / 2, "p_payout": 0.5, "p_lost": 0.4, "p_pass": 0.6}
    return {"history": {"trades": trades, "sharpe_daily": 1.0, "max_dd_dollars": 2000}, "robust": {"effective_trades": trades, "without_best_5pct": 0.1, "worst_regime": 0.0},
            "accounts": {"pro": a, "direct": a}, "gates": {p: [{"name": "luck", "value": 0, "limit": 1, "ok": ok}] for p in ("pro", "direct")}} | k


def test_ranking_top_share_reasons_and_duplicates():
    cfg = load_yaml("vault.yaml")
    pop = {f"s{i:02}": fake(100 + i) for i in range(21)} | {"loser": fake(-5), "thin": fake(9999, trades=50), "broken": fake(9999, invalid=True), "twin": fake(119.5)}
    g = np.random.default_rng(0)
    d = {i: g.normal(size=300) for i in pop}
    d["twin"] = d["s20"] + 0.01 * g.normal(size=300)
    r = rank.rank(pop, rank.correlations(d), "pro", cfg, frozenset({"s00"}))
    assert r["eligible"] == 21 and r["active"] == ["s20", "s19", "s18"]  # 10% of 21, rounded up
    assert r["duplicates"] == {"twin": "s20"} and r["archived"]["twin"][0] == "duplicate"
    assert r["archived"]["loser"][0] == "negative_economics" and r["archived"]["thin"][0] == "insufficient_trades" and r["archived"]["broken"][0] == "invalid"
    assert "degraded" in r["archived"]["s00"] and set(r["archived"]) | set(r["active"]) == set(pop)
    assert all(k in rank.REASONS for v in r["archived"].values() for k in v)


def test_ranking_and_archiving_never_touch_safety(vault, ready, lab):
    before = snapshot.files(vault.safe)
    ev = vault.ev()
    pop = {"trend_vote": fake(-1000), "other": fake(500)}
    t = rounds.order(vault, ev, pop, {k: np.random.default_rng(i).normal(size=50) for i, k in enumerate(pop)}, "R")
    assert "trend_vote" in t["pro"]["archived"]
    assert snapshot.files(vault.safe) == before and set(safety.verify(vault.safe)) == set(safety.IDS)


def test_profit_cannot_buy_a_way_past_a_failed_gate(vault):
    line = lineage.from_snapshot("rich", vault.safe / "trend_committee_original")
    for g in ([{"name": "deflated Sharpe probability", "value": 0.94, "limit": 0.95, "ok": False}], []):
        with pytest.raises(champions.NotQualified):
            champions.freeze(vault.ev(), line, {"target_r": 2.0}, {"2013": {"target_r": 2.0}}, "pro", GOOD * 9 + g if g else [], {"net": 1e9}, 3, BENCH, vault.champions)
    assert not vault.ev().of("CHAMPION_FROZEN")


def test_champions_freeze_verify_retire_and_stay(vault):
    ev, before = vault.ev(), snapshot.files(vault.safe)
    for i in range(3):
        base = lineage.from_snapshot("multi_horizon_original", vault.safe / "multi_horizon_original")
        line = lineage.Line(f"champ_{i}", base.root, base.function, base.base_params, base.chain, base.digest, base.home, base.max_trades)
        champions.freeze(ev, line, {"target_r": 2.0 + i}, {"2013": {"target_r": 2.0 + i}}, "pro", GOOD, {}, 3, BENCH, vault.champions)
    assert champions.verify(ev, vault.champions) and len(champions.current(ev)) == 3
    line.id = "champ_9"
    with pytest.raises(champions.NotQualified, match="slots are taken"):
        champions.freeze(ev, line, {"target_r": 9.0}, {}, "pro", GOOD, {}, 3, BENCH, vault.champions)
    champions.retire(ev, "champ_0", "forward results fell short")
    assert "champ_0" not in champions.current(ev) and (vault.champions / "pro" / "champ_0" / "MANIFEST.json").exists()
    grandchild = lineage.resolve("champion:champ_1", champions.paths(ev, vault.champions))
    assert grandchild.chain == [{"target_r": 3.0}] and grandchild.root == "multi_horizon_original"
    p = vault.champions / "pro" / "champ_0" / "strategy.json"
    p.write_text(p.read_text() + " ")
    with pytest.raises(IntegrityError):  # retired champions stay protected
        champions.verify(ev, vault.champions)
    assert snapshot.files(vault.safe) == before


# ---- history, data --------------------------------------------------------------------------------------------
def test_trial_count_never_falls(tmp_path):
    ev, p = Events(tmp_path / "e.jsonl"), tmp_path / "l.jsonl"
    base = trials.count(ev, p)
    for name in ("kid", "kid", "renamed_kid"):  # a repeat is one trial; a rename counts again
        trials.add({"strategy": name, "params": {"x": 1}, "experiment": "E", "parent": "safety:a", "root": "a"}, p)
    assert trials.mark(ev, p) == base + 2
    p.write_text(p.read_text().splitlines()[0] + "\n")
    with pytest.raises(HistoryError, match="History is missing"):
        trials.count(Events(tmp_path / "e.jsonl"), p)
    with pytest.raises(ValueError):
        trials.add({"strategy": "x", "params": {}}, p)


def test_real_history_is_all_there():
    ev = Events()
    assert trials.count(ev) >= 439
    if not ev.of("ROUND_FINISHED"):
        assert trials.count(ev) == 440  # 341 settings, 98 looks and EXP-507


def test_event_log_cannot_be_edited(tmp_path):
    p = tmp_path / "e.jsonl"
    ev = Events(p)
    for i in range(3):
        ev.add("X", i=i)
    lines = p.read_text().splitlines()
    for broken in (lines[1:], [lines[0], lines[2]], [lines[0].replace('"i": 0', '"i": 7'), *lines[1:]]):
        p.write_text("\n".join(broken) + "\n")
        with pytest.raises(HistoryError):
            Events(p)


def test_used_data_cannot_become_unseen(vault):
    ev = vault.ev()
    with pytest.raises(HistoryError, match="cannot be relabelled"):
        datasets.register(ev, "dev", datasets.INDEPENDENT, "2013-01-01", "2018-12-31", True)
    with pytest.raises(HistoryError, match="overlaps dev"):
        datasets.register(ev, "fresh_name", datasets.INDEPENDENT, "2015-01-01", "2016-12-31", True)
    with pytest.raises(datasets.DataRefused):
        datasets.validation_allowed(ev, "dev", "VAL-1")
    datasets.consume(ev, "old", "VAL-1", "used")
    with pytest.raises(datasets.DataRefused, match="already influenced"):
        datasets.validation_allowed(ev, "old", "VAL-2")
    with pytest.raises(HistoryError):
        datasets.register(ev, "old_again", datasets.INDEPENDENT, "2011-01-01", "2012-01-01", True)


def test_ordinary_research_cannot_open_sealed_data(vault, lab, ready, tmp_path):
    for n in ("sealed", "old"):
        with pytest.raises(datasets.DataRefused):
            datasets.access(vault.ev(), n, "ROUND-T1", "curiosity")
    lab.s = replace(lab.s, dates=lab.s.dates + np.timedelta64(365 * 11, "D"))  # bars that claim to be from 2024
    with pytest.raises(datasets.DataRefused, match="sealed holdout"):
        rounds.run(ready, vault, lab, quiet)
    p = tmp_path / "s.npz"
    s = lab.s
    np.savez(p, **{k: getattr(s, k) for k in ("dates", "symbols", "o", "h", "l", "c", "v", "prev", "tradable")})
    with pytest.raises(holdout.HoldoutSealed):  # the file loader refuses it as well
        type(s).load(p)
    snap = snapshot.load(safety.SAFETY / "trend_committee_original")
    with pytest.raises(snap.holdout.HoldoutSealed):  # and so does the copy inside each snapshot
        snap.data.Sessions.load(p)


def test_real_registry_is_honest():
    d = datasets.view(Events())
    assert not d["nq_2013_2018"]["unseen"] and not d["nq_2019_2022"]["unseen"]
    assert d["nq_2023_2026"]["unseen"] and d["nq_2010_2012"]["unseen"] and d["nq_2010_2012"]["reserved_for"] == "EXP-401"
    assert not holdout.consumed()


def one_shot(**k):
    return {"id": "VAL-1", "strategy": "trend_committee_original", "strategy_digest": "abc", "setting": {"votes": 5}, "dataset": "old", "start": "2010-06-06", "end": "2012-12-31",
            "execution": "next open", "account_rules": "v", "primary_metric": "ci90_low", "secondary_metrics": ["profit_factor"], "pass_if": {"ci90_low": [">", 0], "profit_factor": [">=", 1.05]},
            "min_trades": 100, "method": "block bootstrap", "decision_rule": "all must hold", "schedule": "once"} | k


def test_one_shot_validation_is_complete_single_use_and_blocked_for_descendants(vault, tmp_path):
    ev, box = vault.ev(), tmp_path / "v"
    with pytest.raises(ValueError, match="min_trades"):
        oneshot.preregister(ev, one_shot(min_trades=None), folder=box)
    with pytest.raises(datasets.DataRefused, match="shaped this strategy"):
        oneshot.preregister(ev, one_shot(), frozenset({"old"}), box)
    with pytest.raises(datasets.DataRefused):
        oneshot.preregister(ev, one_shot(dataset="dev", start="2013-01-01", end="2014-01-01"), folder=box)
    with pytest.raises(datasets.DataRefused, match="owner's written approval"):
        oneshot.preregister(ev, one_shot(dataset="sealed", start="2023-01-01", end="2024-01-01"), folder=box)
    oneshot.preregister(ev, one_shot(), folder=box)
    m = {"trades": 50, "ci90_low": 0.1, "profit_factor": 1.4}
    assert oneshot.decide(one_shot(), m) == "INCONCLUSIVE"  # too little evidence is not a pass
    assert oneshot.decide(one_shot(), m | {"trades": 150, "ci90_low": -0.1}) == "FAIL"
    with pytest.raises(PermissionError, match="not the one"):
        oneshot.record(ev, "VAL-1", "changed", m, box)
    assert oneshot.record(ev, "VAL-1", "abc", m | {"trades": 150}, box) == "PASS"
    assert not datasets.view(ev)["old"]["unseen"]
    with pytest.raises(PermissionError):
        oneshot.record(ev, "VAL-1", "abc", m, box)


# ---- forward watching and real evaluations -------------------------------------------------------------------
def test_watching_often_does_not_create_false_passes():
    g = np.random.default_rng(1)
    r = np.where(g.random((3000, 400)) < 1 / 3, 2.0, -1.0)  # exactly no edge
    ever = np.mean([forward.evidence(x).max() >= 20 for x in r])
    assert ever <= 0.05
    good = np.where(g.random((300, 400)) < 0.45, 2.0, -1.0)
    assert np.mean([forward.evidence(x).max() >= 20 for x in good]) > 0.8


def test_forward_watch_needs_a_strategy_frozen_first(tmp_path):
    doc = {"id": "F1", "strategy": "s", "strategy_digest": "abc", "account_rules": "v", "frozen_on": "2027-01-01", "start": "2027-01-04", "checkpoints": [25, 50], "alpha": 0.05,
           "max_trades": 400, "stop_loss_r": 15, "costs": "baseline"}
    with pytest.raises(forward.NotFrozen):
        forward.open_plan(doc, dt.date(2027, 1, 5), tmp_path)
    forward.open_plan(doc, dt.date(2027, 1, 2), tmp_path)
    with pytest.raises(FileExistsError):
        forward.open_plan(doc, dt.date(2027, 1, 2), tmp_path)
    assert forward.add("F1", "abc", "2027-01-05", 1.0, tmp_path)["status"] == "WATCHING"
    with pytest.raises(forward.NotFrozen, match="new challenger"):
        forward.add("F1", "tuned", "2027-01-06", 1.0, tmp_path)


def test_real_evaluation_records_are_separate_and_locked_to_one_version(tmp_path):
    prospective.start({"id": "R1", "strategy": "s", "strategy_digest": "abc", "account": "pro", "account_rules": "v", "start": "2027-01-04"}, tmp_path)
    prospective.log("R1", "abc", "fill", tmp_path, date="2027-01-04", time_ct="09:30", side="sell", contracts=1, price=99.0, signal_price=100.0, order="entry")
    prospective.log("R1", "abc", "fee", tmp_path, date="2027-01-04", kind="purchase", amount=180)
    with pytest.raises(PermissionError, match="new challenger"):
        prospective.log("R1", "other", "fee", tmp_path, date="d", kind="k", amount=1)
    with pytest.raises(ValueError, match="credentials"):
        prospective.log("R1", "abc", "fee", tmp_path, date="d", kind="k", amount=1, account_number=5)
    x = prospective.summary("R1", tmp_path)
    assert x["kind"] == "ACTUAL" and x["average_slippage_points"] == 1.0 and x["net_cash"] == -180 and x["payouts_received"] == 0
    assert os.path.commonpath([prospective.folder(), ROOT / "state"]) == str(ROOT / "state")


def test_effective_trades_shrink_when_results_cluster():
    g = np.random.default_rng(2)
    x = g.normal(size=500)
    assert effective_n(x) > 400
    assert effective_n(np.repeat(g.normal(size=100), 5)) < 200
