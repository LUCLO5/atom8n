"""Who has seen which data. A dataset only ever moves from unseen to consumed."""

from __future__ import annotations

from typing import Any

import numpy as np

from .store import Events, HistoryError

DEVELOPMENT, REUSED, SEALED, INDEPENDENT, FORWARD = "development", "reused validation", "sealed holdout", "independent historical", "prospective forward"
ORDINARY = (DEVELOPMENT, REUSED)


class DataRefused(PermissionError):
    pass


def register(ev: Events, name: str, kind: str, start: str, end: str | None, unseen: bool, **info: Any) -> None:
    if kind not in (DEVELOPMENT, REUSED, SEALED, INDEPENDENT, FORWARD):
        raise ValueError(f"unknown kind {kind}")
    known = view(ev)
    if name in known:
        raise HistoryError(f"{name} is already registered. A dataset cannot be relabelled")
    if unseen:
        for k, d in known.items():
            if not d["unseen"] and start <= (d["end"] or "9999") and d["start"] <= (end or "9999"):
                raise HistoryError(f"{name} overlaps {k}, which has already been used")
    ev.add("DATASET_REGISTERED", name=name, kind=kind, start=start, end=end, unseen=unseen, **info)


def view(ev: Events) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    ev.sync()
    for r in ev.rows:
        if r["event"] == "DATASET_REGISTERED":
            out[r["name"]] = {k: v for k, v in r.items() if k not in ("event", "hash", "name")} | {"accesses": [], "consumed_by": [r["used_by"]] if r.get("used_by") else []}
        elif r["event"] == "DATA_ACCESS":
            out[r["name"]]["accesses"].append({k: r[k] for k in ("at", "experiment", "purpose")})
        elif r["event"] == "DATA_CONSUMED":
            out[r["name"]]["unseen"] = False
            out[r["name"]]["consumed_by"].append(r["experiment"])
    return out


def access(ev: Events, name: str, experiment: str, purpose: str) -> None:
    """Ordinary research. Only data that has already been used may be opened this way."""
    d = view(ev).get(name)
    if d is None:
        raise DataRefused(f"{name} is not registered")
    if d["kind"] not in ORDINARY or d["unseen"]:
        raise DataRefused(f"{name} is {d['kind']} data. Ordinary research cannot open it")
    ev.add("DATA_ACCESS", name=name, experiment=experiment, purpose=purpose)


def check_dates(ev: Events, dates: np.ndarray) -> None:
    """Every date in memory must belong to data that ordinary research may use."""
    ok = np.zeros(len(dates), bool)
    for d in view(ev).values():
        inside = (dates >= np.datetime64(d["start"])) & (dates <= np.datetime64(d["end"] or "9999-12-31"))
        if d["kind"] in ORDINARY:
            ok |= inside
        elif inside.any():
            raise DataRefused(f"the file contains {d['kind']} dates from {d['start']}")
    if not ok.all():
        raise DataRefused("the file contains dates that no registered development dataset covers")


def validation_allowed(ev: Events, name: str, experiment: str) -> dict[str, Any]:
    d = view(ev).get(name)
    if d is None:
        raise DataRefused(f"{name} is not registered")
    if d["kind"] in ORDINARY or not d["unseen"]:
        raise DataRefused(f"{name} has already influenced research. It cannot validate anything")
    if d.get("reserved_for") and d["reserved_for"] != experiment:
        raise DataRefused(f"{name} is reserved for {d['reserved_for']}")
    return d


def consume(ev: Events, name: str, experiment: str, why: str) -> None:
    ev.add("DATA_CONSUMED", name=name, experiment=experiment, why=why)
