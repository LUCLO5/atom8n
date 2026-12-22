"""Frozen champions: immutable snapshots of candidates that met every gate. Empty slots are normal."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from ..config import ROOT
from . import mutate, safety, snapshot
from .lineage import Line
from .snapshot import IntegrityError
from .store import Events

CHAMPIONS = ROOT / "champions"


class NotQualified(PermissionError):
    pass


def current(ev: Events) -> dict[str, dict[str, Any]]:
    """Champions holding a slot, by id. Retired ones keep their snapshot and leave this list."""
    out: dict[str, dict[str, Any]] = {}
    ev.sync()
    for r in ev.rows:
        if r["event"] == "CHAMPION_FROZEN":
            out[r["id"]] = dict(r)
        elif r["event"] == "CHAMPION_RETIRED":
            out.pop(r["id"], None)
        elif r["event"] == "INDEPENDENT_RESULT" and r["id"] in out:
            out[r["id"]]["validated"] = r["passed"]
    return out


def everything(ev: Events) -> dict[str, dict[str, Any]]:
    return {r["id"]: r for r in ev.of("CHAMPION_FROZEN")}


def paths(ev: Events, root: Path = CHAMPIONS) -> dict[str, Path]:
    return {i: root / r["account"] / i for i, r in everything(ev).items()}


def verify(ev: Events, root: Path = CHAMPIONS, run: bool = True, data: Path | None = None) -> dict[str, Any]:
    """Every champion ever frozen, retired ones included."""
    known = paths(ev, root)
    bad: list[str] = []
    for i, r in everything(ev).items():
        bad += snapshot.check_files(known[i], r["files"])
    found = {p for p in root.glob("*/*") if p.is_dir()} if root.exists() else set()
    bad += [f"{p.name}: not in the event log" for p in found - set(known.values())]
    if bad:
        raise IntegrityError("champion check failed, research stops: " + "; ".join(bad[:8]))
    out = {}
    for i, p in known.items():
        out[i] = snapshot.reproduce(p, *(["--data", str(data)] if data and (p / "expected" / "frozen.json").exists() else [])) if run else {}
        if not all(out[i].values()):
            raise IntegrityError(f"champion check failed, research stops: {i} no longer reproduces: {out[i]}")
    return out


def freeze(ev: Events, line: Line, change: dict[str, Any], schedule: dict[str, dict[str, Any]], account: str, gates: list[dict[str, Any]], evidence: dict[str, Any],
           slots: int, bench: dict[str, Any], root: Path = CHAMPIONS, data: Path | None = None) -> Path:
    """Only a candidate with every gate met may enter, and only into an empty slot. Profit does not matter here."""
    failed = [g["name"] for g in gates if not g["ok"]]
    if not gates or failed:
        raise NotQualified(f"{line.id} fails {len(failed)} gates: {', '.join(failed) or 'none were evaluated'}")
    held = [i for i, r in current(ev).items() if r["account"] == account]
    if len(held) >= slots:
        raise NotQualified(f"all {slots} {account} slots are taken")
    if line.id in everything(ev) or line.id in safety.IDS:
        raise NotQualified(f"{line.id} already has a protected snapshot")
    dest = safety.guard(root / account / line.id)
    if dest.exists():
        raise FileExistsError(dest)
    spec: dict[str, Any] = {"id": line.id, "family": line.root, "function": line.function, "frozen_params": change or line.base_params, "schedule": schedule, "contracts": 1, "root": "MNQ", **bench}
    if change or line.chain:
        spec |= {"base_params": line.base_params, "chain": line.chain, "frozen_params": change}
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / line.id
        if line.home:  # inherit the parent's frozen code, never the live package
            shutil.copytree(line.home / "src", d / "src", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(line.home / "configs", d / "configs")
            (d / "reproduce.py").write_bytes(snapshot.RUNNER.read_bytes())
            (d / "strategy.json").write_text(json.dumps(spec, indent=1))
        else:
            snapshot.write(d, "HEAD", spec, {})
        v = d / "src" / "atom8n" / "vault"
        v.mkdir(exist_ok=True)
        (v / "__init__.py").write_text("")
        (v / "mutate.py").write_bytes(Path(mutate.__file__).read_bytes())
        got = snapshot.reproduce(d, "--emit", *(["--data", str(data)] if data else []))
        (d / "expected").mkdir()
        (d / "expected" / "synthetic.json").write_text(json.dumps(got["synthetic"]))
        for k, x in got.get("real", {}).items():
            (d / "expected" / f"{k}.json").write_text(json.dumps(x))
        (d / "MANIFEST.json").write_text(json.dumps({"id": line.id, "status": "FROZEN CHAMPION, NOT INDEPENDENTLY VALIDATED", "account": account, "parent_digest": line.digest,
                                                     "gates": gates, "evidence": evidence}, indent=1, default=float))
        shutil.copytree(d, dest, ignore=shutil.ignore_patterns("__pycache__"))
    tree = snapshot.files(dest)
    ev.add("CHAMPION_FROZEN", id=line.id, account=account, digest=snapshot.digest(tree), files=tree)
    return dest


def retire(ev: Events, cid: str, reason: str) -> None:
    """Frees the slot. The snapshot is untouched and stays under integrity checks."""
    if cid not in current(ev):
        raise ValueError(f"{cid} does not hold a slot")
    if not reason:
        raise ValueError("a retirement needs a reason")
    ev.add("CHAMPION_RETIRED", id=cid, reason=reason)
