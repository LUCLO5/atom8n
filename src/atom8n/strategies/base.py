"""Strategy contract.

A strategy maps causal features to order intents. It never sees the account and never picks a size.
`generate` runs on full history in research and on history-so-far in paper trading: the same code.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import product
from typing import Any

import numpy as np

from ..calendar import RTH_OPEN, slot
from ..data import Sessions
from ..features import Features
from ..fills import TICK, Kind

INTENT = np.dtype([
    ("row", "i4"), ("slot", "i4"), ("side", "i1"), ("kind", "i1"), ("price", "f8"), ("stop", "f8"),
    ("target", "f8"), ("expiry", "i4"), ("exit_slot", "i4"), ("trail", "f8"), ("oco", "i4"),
])
EXIT = slot(14, 59)  # default time exit: open of the last cash-session minute


@dataclass
class Signals:
    intents: np.ndarray
    exit_long: np.ndarray | None = None  # (days, MINUTES) bool, judged at bar close
    exit_short: np.ndarray | None = None


Generator = Callable[[Sessions, Features, dict[str, Any]], Signals]


@dataclass(frozen=True)
class Strategy:
    name: str
    title: str
    origin: str  # published | adapted | original
    fn: Generator
    grid: dict[str, list[Any]] = field(hash=False)
    source: str = ""
    rationale: str = ""
    adaptation: str = ""
    max_trades: int = 1
    family: str = ""
    entry: str = ""
    exits: str = ""
    regime: str = ""
    proxy: str = ""  # anything inferred from bars that bars cannot actually show
    history: int = 160  # sessions of context the signal needs when run live

    def configs(self) -> list[dict[str, Any]]:
        keys = list(self.grid)
        return [dict(zip(keys, v)) for v in product(*self.grid.values())]

    def generate(self, s: Sessions, f: Features, p: dict[str, Any]) -> Signals:
        sig = self.fn(s, f, p)
        x = sig.intents
        ok = (
            s.tradable[x["row"]]
            & np.isfinite(x["stop"])
            & np.isfinite(x["price"])
            & ~np.isnan(s.c[x["row"], x["slot"]])  # no print at decision time (halt, outage): no decision
            & ((x["row"] < len(s) - 1) | (x["slot"] <= s.now))
        )
        x = x[ok]
        ref = x["price"]
        x = x[x["side"] * (ref - x["stop"]) >= 4 * TICK]  # a stop inside one point is noise, not risk control
        sig.intents = x[np.lexsort((-x["side"], x["slot"], x["row"]))]
        return sig


def intents(
    row: Any, slot: Any, side: Any, price: Any, stop: Any, *, kind: int = Kind.MARKET, target: Any = np.nan,
    expiry: Any = EXIT - 30, exit_slot: Any = EXIT, trail: Any = np.nan, oco: Any = -1,
) -> np.ndarray:
    row = np.atleast_1d(np.asarray(row))
    out = np.zeros(len(row), INTENT)
    with np.errstate(invalid="ignore"):  # NaN sides belong to NaN prices, which Strategy.generate drops
        for k, v in dict(row=row, slot=slot, side=side, kind=kind, price=price, stop=stop, target=target,
                         expiry=expiry, exit_slot=exit_slot, trail=trail, oco=oco).items():
            out[k] = v
    return out


def up(x: Any) -> Any:
    return np.ceil(np.asarray(x) / TICK - 1e-9) * TICK


def dn(x: Any) -> Any:
    return np.floor(np.asarray(x) / TICK + 1e-9) * TICK


def directional(side: Any, x: Any) -> Any:
    """Round a protective level away from the position (never flatters risk)."""
    return np.where(np.asarray(side) > 0, dn(x), up(x))


def bar_slot(j: Any, k: int) -> Any:
    """Closing slot of cash-session k-minute bar j."""
    return RTH_OPEN + (np.asarray(j) + 1) * k - 1
