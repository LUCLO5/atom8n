"""The seal on 2023-2026.

1. Ingestion throws away every bar on or after SEAL_START before computing anything, so the research data file does not
   contain the holdout. There is nothing to leak.
2. Any file that does contain sealed dates is refused at load time, with or without good intentions.
3. The only way round is `unseal`, which needs an eligible, committed, pushed experiment and the owner's approval text.
   It writes to the access log before it returns.
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import ROOT

SEAL_START = np.datetime64("2023-01-01")
LOG = ROOT / "research" / "holdout_log.jsonl"
APPROVAL = "I approve one blind test of {experiment}"


class HoldoutSealed(PermissionError):
    pass


@dataclass(frozen=True)
class Permit:
    """Proof that an unsealing was approved and logged. Only `unseal` should create one."""

    experiment: str
    commit: str


def check(dates: np.ndarray, permit: Permit | None = None) -> None:
    if len(dates) and dates.max() >= SEAL_START and permit is None:
        raise HoldoutSealed(f"data contains dates from {SEAL_START} on, which are sealed. Re-run: atom8n ingest --archive <zip>")


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def log(event: str, **data: object) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "event": event, **data}) + "\n")


def consumed() -> list[dict]:  # type: ignore[type-arg]
    rows = [json.loads(x) for x in LOG.read_text().splitlines()] if LOG.exists() else []
    return [r for r in rows if r["event"] == "UNSEALED"]


def unseal(experiment: str, approval: str) -> Permit:
    """One blind test, once. Refuses unless the experiment is eligible, pushed and explicitly approved."""
    from .experiments import load_result, pushed_commit, spec_path

    if consumed():
        raise HoldoutSealed("the holdout has already been used; a new untouched period is required")
    if approval != APPROVAL.format(experiment=experiment):
        raise HoldoutSealed("owner approval text missing or wrong")
    if load_result(experiment).get("eligible_for_blind_test") is not True:
        raise HoldoutSealed(f"{experiment} has not met the requirements for a blind test")
    commit = pushed_commit(spec_path(experiment))
    log("UNSEALED", experiment=experiment, commit=commit)
    return Permit(experiment, commit)


def slice_dates(path: Path) -> tuple[str, str]:
    d = np.load(path)["dates"]
    return str(d[0]), str(d[-1])
