"""Challengers: registered copies of a parent with a named change. The parent is only ever read."""

from __future__ import annotations

import importlib
import inspect
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import yaml

from ..config import ROOT, fingerprint
from ..data import Sessions
from ..features import Features
from ..kernel import simulate
from ..strategies import REGISTRY
from ..strategies.base import Signals
from . import mutate, safety, snapshot

CHALLENGERS = ROOT / "challengers"
FIELDS = ("id", "parent", "root", "experiment", "hypothesis", "expected_effect", "change", "search_space", "settings", "trial_budget", "seed", "hashes")


def live_digest() -> str:
    """Hash of the live modules a library strategy runs on, helpers included."""
    base = ROOT / "src" / "atom8n"
    fs = [*sorted((base / "strategies").glob("*.py")), *(base / f"{m}.py" for m in ("calendar", "data", "features", "fills", "kernel"))]
    return snapshot.digest({p.relative_to(base).as_posix(): snapshot.sha(p.read_bytes()) for p in fs})


@dataclass
class Line:
    """A runnable strategy: a base function, its fixed setting, and the changes stacked on it."""

    id: str
    root: str
    function: str
    base_params: dict[str, Any]
    chain: list[dict[str, Any]]
    digest: str
    home: Path | None  # snapshot folder, or None for the live library
    max_trades: int = 1
    _cache: dict[int, tuple[Any, Any, Signals]] = field(default_factory=dict, repr=False)

    @cached_property
    def module(self) -> ModuleType | None:
        return snapshot.load(self.home) if self.home else None

    def signals(self, s: Sessions, f: Features) -> Signals:
        if id(s) not in self._cache:
            if self.module:
                own = self.module.data.Sessions(**{k: getattr(s, k) for k in s.__dataclass_fields__})
                of = self.module.features.Features(own)
                sig = self.module.strategies.REGISTRY[self.function].generate(own, of, self.base_params)
                sig = Signals(sig.intents, sig.exit_long, sig.exit_short)
            else:
                sig = REGISTRY[self.function].generate(s, f, self.base_params)
            own_changes = self.home and (self.home / "src" / "atom8n" / "vault" / "mutate.py").exists()
            mut = importlib.import_module(f"{self.module.__name__}.vault.mutate") if own_changes and self.module else mutate
            for c in self.chain:  # a champion's earlier changes run on its own frozen copy of the change code
                sig = mut.apply(sig, s, f, c)
            self._cache[id(s)] = (s, f, sig)
        return self._cache[id(s)][2]

    def trades(self, s: Sessions, f: Features, change: dict[str, Any] | None = None) -> np.ndarray:
        sig = self.signals(s, f)
        if change:
            sig = mutate.apply(sig, s, f, change)
        run = self.module.kernel.simulate if self.module else simulate
        return np.asarray(run(s, sig, self.max_trades))


def from_snapshot(sid: str, home: Path) -> Line:
    import json

    x = json.loads((home / "strategy.json").read_text())
    base = "base_params" in x
    mx = snapshot.load(home).strategies.REGISTRY[x["function"]].max_trades
    return Line(sid, x.get("family", sid), x["function"], x["base_params"] if base else x["frozen_params"],
                [*x["chain"], x["frozen_params"]] if base else [], snapshot.digest(snapshot.files(home)), home, mx)


def resolve(ref: str, champions: dict[str, Path], params: dict[str, Any] | None = None, challengers: Path = CHALLENGERS, safe: Path = safety.SAFETY) -> Line:
    """`safety:<id>`, `champion:<id>`, `challenger:<id>` or `library:<name>`."""
    kind, _, name = ref.partition(":")
    if kind == "safety":
        return from_snapshot(name, safe / name)
    if kind == "champion":
        return from_snapshot(name, champions[name])
    if kind == "challenger":
        d = yaml.safe_load((challengers / name / "spec.yaml").read_text())
        r = load_result(name, challengers)
        if not r:
            raise ValueError(f"{name} has no result yet, so it cannot be a parent")
        up = resolve(d["parent"], champions, d.get("parent_params"), challengers, safe)
        return Line(name, up.root, up.function, up.base_params, [*up.chain, r["final_change"]], up.digest, up.home, up.max_trades)
    if kind == "library":
        st = REGISTRY[name]
        if params is None:
            raise ValueError("a library parent needs its fixed setting")
        return Line(name, name, name, params, [], live_digest(), None, st.max_trades)
    raise ValueError(f"unknown parent {ref}")


def load_result(cid: str, challengers: Path = CHALLENGERS) -> dict[str, Any]:
    import json

    p = challengers / cid / "result.json"
    return dict(json.loads(p.read_text())) if p.exists() else {}


def signature(parent_digest: str, grid: dict[str, Any], chain: list[Any]) -> str:
    return fingerprint([parent_digest, chain, {k: sorted(map(str, v)) for k, v in sorted(grid.items())}])


def create(cid: str, parent: str, grid: dict[str, list[Any]], hypothesis: str, expected: str, change: str, experiment: str, seed: int, max_settings: int,
           champions: dict[str, Path], params: dict[str, Any] | None = None, challengers: Path = CHALLENGERS, safe: Path = safety.SAFETY) -> Path:
    """Register a challenger. It gets its own folder; an existing one, or a protected name, is refused."""
    if cid in safety.IDS or cid in REGISTRY or cid in champions or "/" in cid or cid.startswith("."):
        raise FileExistsError(f"{cid} belongs to an existing strategy")
    d = safety.guard(challengers / cid)
    if d.exists():
        raise FileExistsError(f"{cid} already exists. A change needs a new id")
    if not (hypothesis and expected and change):
        raise ValueError("a challenger needs a hypothesis, an expected effect and a description of the change")
    settings = mutate.configs(grid)
    if len(settings) > max_settings:
        raise ValueError(f"{len(settings)} settings, at most {max_settings} allowed")
    up = resolve(parent, champions, params, challengers, safe)
    sig = signature(up.digest, grid, [up.base_params, *up.chain])
    for other in challengers.glob("*/spec.yaml"):
        if yaml.safe_load(other.read_text())["hashes"]["signature"] == sig:
            raise FileExistsError(f"{cid} repeats {other.parent.name}")
    spec = {
        "id": cid, "parent": parent, "root": up.root, "experiment": experiment, "hypothesis": hypothesis, "expected_effect": expected, "change": change,
        "search_space": grid, "settings": len(settings), "trial_budget": len(settings), "seed": seed, "parent_params": params,
        "inherits": {"function": up.function, "base_params": up.base_params, "earlier_changes": up.chain},
        "hashes": {"signature": sig, "parent": up.digest, "config": fingerprint([up.function, up.base_params, up.chain, grid]), "changes_code": code_hash()},
    }
    d.mkdir(parents=True)
    (d / "spec.yaml").write_text(yaml.safe_dump(spec, sort_keys=False, width=110))
    return d


def code_hash() -> str:
    return snapshot.sha(inspect.getsource(mutate).encode())


def load_spec(cid: str, challengers: Path = CHALLENGERS) -> dict[str, Any]:
    x = yaml.safe_load((challengers / cid / "spec.yaml").read_text())
    missing = [k for k in FIELDS if k not in x]
    if missing:
        raise ValueError(f"{cid} is missing {missing}")
    return dict(x)


def tree(specs: list[dict[str, Any]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for x in specs:
        out.setdefault(x["parent"].split(":")[1], []).append(x["id"])
    return out
