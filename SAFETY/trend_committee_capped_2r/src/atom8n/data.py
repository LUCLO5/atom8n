"""In-memory view of gridded sessions, with causal truncation for look-ahead tests and live use."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from . import holdout
from .calendar import MINUTES


@dataclass(frozen=True)
class Sessions:
    dates: np.ndarray
    symbols: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    prev: np.ndarray  # columns: prior cash O,H,L,C and prior full-session C, same contract
    tradable: np.ndarray
    now: int = MINUTES - 1  # last closed slot of the final row; earlier than the end only in live use

    def __len__(self) -> int:
        return len(self.dates)

    @staticmethod
    def load(path: Path, permit: holdout.Permit | None = None) -> Sessions:
        z = np.load(path)
        holdout.check(z["dates"], permit)
        return Sessions(z["dates"], z["symbols"], z["o"], z["h"], z["l"], z["c"], z["v"], z["prev"], z["tradable"])

    def between(self, start: str, end: str) -> np.ndarray:
        """Row indices with start <= date <= end."""
        return np.flatnonzero((self.dates >= np.datetime64(start)) & (self.dates <= np.datetime64(end)))

    def truncate(self, row: int, slot: int) -> Sessions:
        """Everything known once the bar at (row, slot) has closed. Later bars are erased."""
        def cut(a: np.ndarray, fill: float) -> np.ndarray:
            b = a[: row + 1].copy()
            b[row, slot + 1 :] = fill
            return b

        return replace(
            self, dates=self.dates[: row + 1], symbols=self.symbols[: row + 1],
            o=cut(self.o, np.nan), h=cut(self.h, np.nan), l=cut(self.l, np.nan), c=cut(self.c, np.nan),
            v=cut(self.v, 0), prev=self.prev[: row + 1], tradable=self.tradable[: row + 1], now=slot,
        )


def synthetic(days: int = 60, seed: int = 0, drift: float = 0.0, start: float = 20000.0) -> Sessions:
    """Random-walk bars for TESTS ONLY. Never used as market evidence."""
    rng = np.random.default_rng(seed)
    n = days * MINUTES
    c = np.round((start + np.cumsum(rng.normal(drift, 5.0, n))) * 4) / 4
    o = np.r_[start, c[:-1]]
    h = np.maximum(o, c) + np.round(rng.exponential(2.0, n) * 4) / 4
    l = np.minimum(o, c) - np.round(rng.exponential(2.0, n) * 4) / 4
    O, H, L, C = (x.reshape(days, MINUTES) for x in (o, h, l, c))
    V = rng.integers(10, 500, (days, MINUTES))
    from .calendar import RTH_CLOSE as E
    from .calendar import RTH_OPEN as S

    prev = np.full((days, 5), np.nan)
    prev[1:] = np.c_[O[:-1, S], H[:-1, S:E].max(1), L[:-1, S:E].min(1), C[:-1, E - 1], C[:-1, -1]]
    d0 = np.busday_offset(np.datetime64("2024-01-02"), np.arange(days))
    trad = np.ones(days, bool)
    trad[0] = False
    return Sessions(d0, np.array(["TEST"] * days), O, H, L, C, V, prev, trad)
