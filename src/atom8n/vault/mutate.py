"""The changes a challenger may make to its parent's signals. Each uses only what is known when the signal fires."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from itertools import product
from typing import Any

import numpy as np

from ..calendar import RTH_OPEN, slot
from ..data import Sessions
from ..features import Features
from ..fills import TICK
from ..strategies.base import Signals, directional

Op = Callable[[np.ndarray, Sessions, Features, Any], np.ndarray]


def _target_r(x: np.ndarray, s: Sessions, f: Features, v: float) -> np.ndarray:
    x["target"] = np.round((x["price"] + v * (x["price"] - x["stop"])) / TICK) * TICK if v else np.nan
    return x


def _stop_scale(x: np.ndarray, s: Sessions, f: Features, v: float) -> np.ndarray:
    x["stop"] = directional(x["side"], x["price"] - v * (x["price"] - x["stop"]))
    return x


def _trail_r(x: np.ndarray, s: Sessions, f: Features, v: float) -> np.ndarray:
    x["trail"] = v * np.abs(x["price"] - x["stop"])
    return x


def _exit_at(x: np.ndarray, s: Sessions, f: Features, v: str) -> np.ndarray:
    h, m = map(int, v.split(":"))
    x["exit_slot"] = np.minimum(x["exit_slot"], slot(h, m))
    return x[x["slot"] < x["exit_slot"]]


def _vol_rank(f: Features) -> np.ndarray:
    """Where today's ATR (known before the open) sits among the previous 250 sessions, 0 to 1."""
    a = f.atr_pct
    out = np.full(len(a), np.nan)
    for i in range(60, len(a)):
        w = a[max(0, i - 250) : i]
        w = w[np.isfinite(w)]
        if len(w) >= 50 and np.isfinite(a[i]):
            out[i] = (w < a[i]).mean()
    return out


def _vol_max(x: np.ndarray, s: Sessions, f: Features, v: float) -> np.ndarray:
    return x[_vol_rank(f)[x["row"]] <= v]


def _vol_min(x: np.ndarray, s: Sessions, f: Features, v: float) -> np.ndarray:
    return x[_vol_rank(f)[x["row"]] >= v]


def _with_trend(x: np.ndarray, s: Sessions, f: Features, v: int) -> np.ndarray:
    return x[np.sign(f.prev_close - f.daily_ma(v))[x["row"]] == x["side"]]


def _gap_max(x: np.ndarray, s: Sessions, f: Features, v: float) -> np.ndarray:
    x = x[x["slot"] >= RTH_OPEN]  # the gap is unknown before the cash open
    return x[(np.abs(f.rth_open - f.prev_close) <= v * f.atr)[x["row"]]]


OPS: dict[str, tuple[Op, str]] = {
    "target_r": (_target_r, "profit target as a multiple of risk; 0 removes it"),
    "stop_scale": (_stop_scale, "stop distance as a multiple of the parent's"),
    "trail_r": (_trail_r, "trailing stop, as a multiple of risk"),
    "exit_at": (_exit_at, "earlier time exit, CT"),
    "vol_max": (_vol_max, "skip days whose volatility rank is above this"),
    "vol_min": (_vol_min, "skip days whose volatility rank is below this"),
    "with_trend": (_with_trend, "trade only with the trend of this many days"),
    "gap_max": (_gap_max, "skip days that open further than this many ATR from the prior close"),
}


def configs(grid: dict[str, list[Any]]) -> list[dict[str, Any]]:
    bad = [k for k in grid if k not in OPS]
    if bad or not grid:
        raise ValueError(f"unknown or missing change {bad}; choose from {sorted(OPS)}")
    return [dict(zip(grid, v)) for v in product(*grid.values())]


def apply(sig: Signals, s: Sessions, f: Features, changes: dict[str, Any]) -> Signals:
    """Never edits the parent's signals: works on a copy."""
    x = sig.intents.copy()
    for op, v in changes.items():
        x = OPS[op][0](x, s, f, v)
    x = x[x["side"] * (x["price"] - x["stop"]) >= 4 * TICK]
    return replace(sig, intents=x)
