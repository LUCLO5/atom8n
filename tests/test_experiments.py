"""Registration cannot be skipped, and the seal cannot be talked round."""

import json

import numpy as np
import pytest

from atom8n import experiments as ex
from atom8n import holdout
from atom8n.config import load_yaml
from atom8n.strategies import LIBRARY, LIBRARY2, LIBRARY3, REGISTRY


def specs():
    import yaml
    return [yaml.safe_load(p.read_text()) for p in sorted(ex.SPECS.glob("EXP-*.yaml"))]


def test_every_round_3_strategy_is_registered_exactly_once_and_matches_the_code():
    s = [x for x in specs() if x.get("strategy")]
    assert sorted(x["strategy"] for x in s) == sorted(st.name for st in LIBRARY3)
    for x in s:
        st = REGISTRY[x["strategy"]]
        assert x["parameters"] == st.grid and x["source_hash"] == ex.source_hash(st) and x["max_configurations"] == len(st.configs())
        assert all(x[k] for k in ("hypothesis", "why_now", "entry", "exit", "statistics", "account_success", "reject_if", "position_sizing"))


def test_budget_counts_everything_ever_tried():
    b = load_yaml("protocol_v3.yaml")["budget"]
    assert b["prior_configs"] == sum(len(s.configs()) for s in [*LIBRARY, *LIBRARY2])
    assert sum(len(s.configs()) for s in LIBRARY3) <= b["max_configs"]


def test_gates_were_not_loosened():
    a, c = load_yaml("protocol_v2.yaml")["gates"], load_yaml("protocol_v3.yaml")["gates"]
    assert all(c["statistical"][k] == v for k, v in a["pre_holdout"].items()) and c["holdout"] == a["holdout"]
    p, q = c["payout"], a["account"]
    assert (p["p_payout_min"], p["p_fail_before_payout_max"], p["adverse_p_payout_min"], p["p_payout_over_no_edge_min"]) == (
        q["pass_probability_min"], q["failure_probability_max"], q["adverse_pass_probability_min"], q["pass_edge_over_no_edge_min"])


def test_unregistered_uncommitted_or_unpushed_work_is_refused(monkeypatch):
    with pytest.raises(ex.NotRegistered):
        ex.verify("EXP-999")
    monkeypatch.setattr(ex, "git", lambda *a: " M file" if a[0] == "status" else "")
    with pytest.raises(ex.NotRegistered, match="not committed"):
        ex.verify("EXP-301")
    monkeypatch.setattr(ex, "git", lambda *a: {"status": "", "log": "abc", "rev-parse": "b", "ls-remote": ""}[a[0]])
    with pytest.raises(ex.NotRegistered, match="not on GitHub"):
        ex.verify("EXP-301")


def test_code_changed_after_registration_is_refused(monkeypatch):
    monkeypatch.setattr(ex, "pushed_commit", lambda p: "abc")
    ex.verify("EXP-301")
    monkeypatch.setattr(ex, "source_hash", lambda s: "different")
    with pytest.raises(ex.NotRegistered, match="changed after registration"):
        ex.verify("EXP-301")


def test_a_registered_experiment_cannot_be_rewritten():
    with pytest.raises(FileExistsError):
        ex.write_spec("EXP-301", LIBRARY3[0], "A", "x")


def test_holdout_needs_approval_eligibility_and_an_unused_seal(monkeypatch, tmp_path):
    monkeypatch.setattr(holdout, "LOG", tmp_path / "log.jsonl")
    with pytest.raises(holdout.HoldoutSealed, match="approval"):
        holdout.unseal("EXP-301", "yes please")
    ok = holdout.APPROVAL.format(experiment="EXP-301")
    monkeypatch.setattr(ex, "load_result", lambda e: {"eligible_for_blind_test": False})
    with pytest.raises(holdout.HoldoutSealed, match="requirements"):
        holdout.unseal("EXP-301", ok)
    monkeypatch.setattr(ex, "load_result", lambda e: {"eligible_for_blind_test": True})
    monkeypatch.setattr(ex, "pushed_commit", lambda p: "abc")
    assert holdout.unseal("EXP-301", ok).commit == "abc"
    assert json.loads((tmp_path / "log.jsonl").read_text())["event"] == "UNSEALED"
    with pytest.raises(holdout.HoldoutSealed, match="already been used"):
        holdout.unseal("EXP-301", ok)


def test_real_holdout_is_unused_and_loader_checks_dates():
    assert not holdout.consumed()
    holdout.check(np.array(["2022-12-30"], "datetime64[D]"))
    with pytest.raises(holdout.HoldoutSealed):
        holdout.check(np.array(["2022-12-30", "2023-01-03"], "datetime64[D]"))


def test_round_3_trials_cannot_start_without_registration():
    from atom8n.orchestrator import Research

    r = Research.__new__(Research)
    r.version = 3
    with pytest.raises(PermissionError, match="registration"):
        r.run_trials()


def test_turn_of_month_uses_the_calendar_only():
    from atom8n.strategies.library3 import month_position

    d = np.array(["2022-04-28", "2022-04-29", "2022-05-02", "2022-05-04"], "datetime64[D]")
    assert month_position(d).tolist() == [-2, -1, 1, 3]
