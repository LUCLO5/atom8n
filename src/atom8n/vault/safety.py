"""The owner's three protected strategies. Nothing in this package can write to SAFETY/.

There is no command to change SAFETY. A change needs the owner's explicit instruction, a new lock file and a new pin
here, all visible in one commit.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import ROOT
from . import snapshot
from .snapshot import IntegrityError

SAFETY = ROOT / "SAFETY"
PINNED_LOCK = "af878b239747ae89001be985a87909e0bf72f8bb3e14cb3f7996014c74316352"
IDS = ("trend_committee_original", "trend_committee_capped_2r", "multi_horizon_original")


def lock(root: Path = SAFETY, pin: str = PINNED_LOCK) -> dict[str, Any]:
    p = root / "LOCK.json"
    if not p.exists() or snapshot.sha(p.read_bytes()) != pin:
        raise IntegrityError("SAFETY/LOCK.json is missing or differs from the pinned lock")
    return dict(json.loads(p.read_text())["snapshots"])


def verify(root: Path = SAFETY, pin: str = PINNED_LOCK, run: bool = True, data: Path | None = None) -> dict[str, dict[str, Any]]:
    """Raise IntegrityError unless every protected file is untouched and every snapshot still behaves the same."""
    locked = lock(root, pin)
    bad = [f"{i}: not in the lock" for i in IDS if i not in locked]
    bad += [f"{p.name}: unexpected folder" for p in root.iterdir() if p.is_dir() and p.name not in locked]
    out = {}
    for sid, x in locked.items():
        bad += snapshot.check_files(root / sid, x["files"])
        if snapshot.digest(x["files"]) != x["digest"]:
            bad.append(f"{sid}: lock digest does not match its own file list")
    if bad:
        raise IntegrityError("SAFETY check failed, research stops: " + "; ".join(bad[:8]))
    for sid, x in locked.items():
        res = snapshot.reproduce(root / sid, *(["--data", str(data)] if data else [])) if run else {}
        if not all(res.values()):
            raise IntegrityError(f"SAFETY check failed, research stops: {sid} no longer reproduces: {res}")
        out[sid] = {"digest": x["digest"], "files": len(x["files"]), "checks": res}
    return out


def manifest(sid: str, root: Path = SAFETY) -> dict[str, Any]:
    return dict(json.loads((root / sid / "MANIFEST.json").read_text()))


def guard(path: Path) -> Path:
    """Every vault write goes through here. Protected folders are refused."""
    p = path.resolve()
    if p.is_relative_to(SAFETY.resolve()):
        raise IntegrityError(f"refused to write inside SAFETY: {p.name}")
    return path
