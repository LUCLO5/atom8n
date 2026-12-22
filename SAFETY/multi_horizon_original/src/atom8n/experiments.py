"""Pre-registration. An experiment runs only if its specification is already on GitHub, unchanged."""

from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path
from typing import Any

import yaml

from .config import ROOT, load_yaml
from .holdout import git
from .strategies import REGISTRY, Strategy

SPECS = ROOT / "research" / "experiments"
RESULTS = ROOT / "research" / "results"


class NotRegistered(PermissionError):
    pass


def spec_path(eid: str) -> Path:
    return SPECS / f"{eid}.yaml"


def source_hash(st: Strategy) -> str:
    """Hash of the strategy function and the module it lives in, so logic cannot drift after registration."""
    mod = inspect.getmodule(st.fn)
    assert mod is not None and mod.__file__ is not None
    return hashlib.sha256((inspect.getsource(st.fn) + "|" + json.dumps(st.grid, sort_keys=True) + "|" + str(st.max_trades)).encode()).hexdigest()[:16]


def write_spec(eid: str, st: Strategy, batch: str, why: str, extra: dict[str, Any] | None = None) -> Path:
    p = load_yaml("protocol_v3.yaml")
    n = len(st.configs())
    spec = {
        "experiment": eid, "batch": batch, "strategy": st.name, "title": st.title,
        "hypothesis": st.rationale, "why_now": why, "entry": st.entry, "exit": st.exits, "conditions": st.regime,
        "proxies": st.proxy or "none", "source": st.source,
        "data": {"development": p["partitions"]["train"], "validation_reused": p["partitions"]["validation"], "holdout": "sealed, not accessed"},
        "parameters": st.grid, "max_configurations": n, "search": "exhaustive over the grid above; nothing else",
        "max_trades_per_day": st.max_trades,
        "position_sizing": p["payout"]["policies"], "costs": "configs/costs.yaml baseline; adverse and severe reported",
        "execution": "next bar open for market orders; stop before target; NQ prices used for MNQ",
        "statistics": p["gates"]["statistical"], "account_success": p["gates"]["payout"],
        "reject_if": "any statistical or payout gate is missed", "stop_after": f"{n} configurations, one judgement",
        "source_hash": source_hash(st), **(extra or {}),
    }
    SPECS.mkdir(parents=True, exist_ok=True)
    path = spec_path(eid)
    if path.exists():
        raise FileExistsError(f"{eid} is already registered; a change needs a new experiment id")
    path.write_text(yaml.safe_dump(spec, sort_keys=False, width=110))
    return path


def pushed_commit(path: Path) -> str:
    """The commit holding this file, if the file is unmodified and that commit is on the remote."""
    rel = str(path.relative_to(ROOT))
    if git("status", "--porcelain", "--", rel):
        raise NotRegistered(f"{rel} is not committed")
    commit = git("log", "-1", "--format=%H", "--", rel)
    if not commit:
        raise NotRegistered(f"{rel} is not committed")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    heads = git("ls-remote", "origin", f"refs/heads/{branch}").split()
    if not heads:
        raise NotRegistered(f"branch {branch} is not on GitHub")
    git("merge-base", "--is-ancestor", commit, heads[0])  # raises unless GitHub already has it
    return commit


def verify(eid: str) -> tuple[dict[str, Any], str]:
    path = spec_path(eid)
    if not path.exists():
        raise NotRegistered(f"{eid} has no specification")
    spec = yaml.safe_load(path.read_text())
    commit = pushed_commit(path)
    if spec.get("strategy") in REGISTRY:
        st = REGISTRY[spec["strategy"]]
        if spec["parameters"] != st.grid or spec["source_hash"] != source_hash(st):
            raise NotRegistered(f"{eid}: code or grid changed after registration; register a new experiment")
    return spec, commit


def load_result(eid: str) -> dict[str, Any]:
    p = RESULTS / f"{eid}.json"
    return json.loads(p.read_text()) if p.exists() else {}
