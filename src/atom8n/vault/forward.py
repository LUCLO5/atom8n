"""Watching a frozen strategy on new days without fooling ourselves by checking often.

The test is a betting martingale. Start with 1 unit and stake small fixed shares on "the average trade makes money".
If the true average is zero or less, the chance that the stake ever reaches 20 is at most 5%, however often we look
(Ville's inequality). The only assumption is that no trade loses more than FLOOR times its risk.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from ..config import ROOT
from . import safety

FOLDER = ROOT / "research" / "forward"
FLOOR = 4.0  # worst trade in 2017-2022 was about -1.1R
STAKES = np.array([0.02, 0.04, 0.08, 0.12, 0.16, 0.20])
PLAN = ("id", "strategy", "strategy_digest", "account_rules", "frozen_on", "start", "checkpoints", "alpha", "max_trades", "stop_loss_r", "costs")


class NotFrozen(PermissionError):
    pass


def evidence(r: np.ndarray) -> np.ndarray:
    """Evidence against "no edge" after each trade. 1 is none; 20 is the 5% level."""
    r = np.asarray(r, float)
    if len(r) and r.min() < -FLOOR:
        raise ValueError(f"a trade lost more than {FLOOR}R, so this test no longer holds")
    return np.asarray(np.exp(np.cumsum(np.log1p(STAKES[:, None] * r[None, :]), axis=1)).mean(0)) if len(r) else np.zeros(0)


def status(r: np.ndarray, plan: dict[str, Any]) -> dict[str, Any]:
    e = evidence(r)
    n, need = len(e), 1 / plan["alpha"]
    crossed = np.flatnonzero(e >= need)
    if len(crossed):
        s = "PASS"
    elif n and np.cumsum(r).min() <= -plan["stop_loss_r"]:
        s = "STOPPED"  # a loss limit, not a statistical finding
    elif n >= plan["max_trades"]:
        s = "INCONCLUSIVE"
    else:
        s = "WATCHING"
    return {"status": s, "trades": n, "evidence": float(e.max()) if n else 1.0, "needed": need, "mean_r": float(np.mean(r)) if n else None,
            "next_checkpoint": next((c for c in plan["checkpoints"] if c > n), None)}


def open_plan(doc: dict[str, Any], today: dt.date, folder: Path = FOLDER) -> Path:
    missing = [k for k in PLAN if doc.get(k) in (None, "", [])]
    if missing:
        raise ValueError(f"a forward plan must state {', '.join(missing)}")
    if not (dt.date.fromisoformat(str(doc["frozen_on"])) <= today < dt.date.fromisoformat(str(doc["start"]))):
        raise NotFrozen("the strategy must be frozen before the first watched day")
    d = safety.guard(folder / doc["id"])
    d.mkdir(parents=True)  # an existing plan is never replaced
    (d / "plan.yaml").write_text(yaml.safe_dump(doc, sort_keys=False))
    return d


def add(fid: str, digest: str, date: str, r: float, folder: Path = FOLDER) -> dict[str, Any]:
    """Append one simulated forward trade. A changed strategy cannot use this record."""
    d = folder / fid
    plan = yaml.safe_load((d / "plan.yaml").read_text())
    if digest != plan["strategy_digest"]:
        raise NotFrozen("this is not the strategy that was frozen. A change is a new challenger with a new plan")
    if date < str(plan["start"]):
        raise ValueError("that day is before the watch began")
    p = d / "trades.jsonl"
    old = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
    if old and date < old[-1]["date"]:
        raise ValueError("trades are added in date order")
    with p.open("a") as f:
        f.write(json.dumps({"date": date, "r": r, "kind": "simulated forward"}) + "\n")
    return status(np.array([x["r"] for x in old] + [r]), plan)


def trades_needed(r: np.ndarray, keep: float, seed: int = 0, reps: int = 2000, horizon: int = 1500, alpha: float = 0.05) -> dict[str, float | None]:
    """For planning: how long the test takes if future trades resemble `r` with only `keep` of its average."""
    rng = np.random.default_rng(seed)
    x = r - (1 - keep) * r.mean()
    draws = np.maximum(x[rng.integers(0, len(x), (reps, horizon))], -FLOOR)
    e = np.exp(np.cumsum(np.log1p(STAKES[:, None, None] * draws[None]), axis=2)).mean(0) >= 1 / alpha
    first = np.where(e.any(1), e.argmax(1) + 1, horizon + 1)
    med = float(np.median(first))
    return {"median": med if med <= horizon else None, "within_100": float((first <= 100).mean()), "within_250": float((first <= 250).mean()), "within_500": float((first <= 500).mean())}
