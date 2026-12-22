"""The owner's protected strategies, one per slot. Nothing in this package can write to SAFETY/.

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
PINNED_LOCK = "0f42bbff739920985fe7c3229239b449654b16630a8ee9bfab9c27a9ec705da5"
# Slot order. Each digest is pinned on its own, so a rewritten lock file cannot swap one snapshot for another.
DIGESTS = {
    "trend_committee_original": "f67c830b6cd2eb8425b2f4b9b7a134a8234a1821a6a9f2fb06cbffb3d952b427",
    "trend_committee_capped_2r": "cb46216a34ed11b8075c7e52d7216cc76b0e0bef2370a7cfa019bf17e1e7f0a3",
    "multi_horizon_original": "e759f3ac1b3aafb06d76ba04800e5a09008114211428cf70474e21fa551d6729",
    "moving_average_8_55": "d5f77c9976043cc43a0c2039ffbcd466c202e2d4252211a43907424442eeb875",
}
IDS = tuple(DIGESTS)


def lock(root: Path = SAFETY, pin: str = PINNED_LOCK) -> dict[str, Any]:
    p = root / "LOCK.json"
    if not p.exists() or snapshot.sha(p.read_bytes()) != pin:
        raise IntegrityError("SAFETY/LOCK.json is missing or differs from the pinned lock")
    return dict(json.loads(p.read_text())["snapshots"])


def verify(root: Path = SAFETY, pin: str = PINNED_LOCK, run: bool = True, data: Path | None = None) -> dict[str, dict[str, Any]]:
    """Raise IntegrityError unless every protected file is untouched and every snapshot still behaves the same."""
    locked = lock(root, pin)
    bad = [f"{i}: not in the lock" for i in IDS if i not in locked] + [f"{i}: not pinned" for i in locked if i not in DIGESTS]
    bad += [f"{p.name}: unexpected folder" for p in root.iterdir() if p.is_dir() and p.name not in locked]
    out = {}
    for sid, x in locked.items():
        bad += snapshot.check_files(root / sid, x["files"])
        if not snapshot.digest(x["files"]) == x["digest"] == DIGESTS.get(sid):
            bad.append(f"{sid}: digest differs from the pinned one")
    if bad:
        raise IntegrityError("SAFETY check failed, research stops: " + "; ".join(bad[:8]))
    for sid, x in locked.items():
        res = snapshot.reproduce(root / sid, *(["--data", str(data)] if data else [])) if run else {}
        if not all(res.values()):
            raise IntegrityError(f"SAFETY check failed, research stops: {sid} no longer reproduces: {res}")
        out[sid] = {"slot": IDS.index(sid) + 1, "digest": x["digest"], "files": len(x["files"]), "checks": res}
    return out


def manifest(sid: str, root: Path = SAFETY) -> dict[str, Any]:
    return dict(json.loads((root / sid / "MANIFEST.json").read_text()))


def guard(path: Path) -> Path:
    """Every vault write goes through here. Protected folders are refused."""
    p = path.resolve()
    if p.is_relative_to(SAFETY.resolve()):
        raise IntegrityError(f"refused to write inside SAFETY: {p.name}")
    return path
