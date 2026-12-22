"""Contract specifications and symbol handling."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Instrument:
    root: str
    tick: float
    multiplier: float
    micro_equiv: int

    @property
    def tick_value(self) -> float:
        return self.tick * self.multiplier


NQ = Instrument("NQ", 0.25, 20.0, 10)
MNQ = Instrument("MNQ", 0.25, 2.0, 1)
INSTRUMENTS = {"NQ": NQ, "MNQ": MNQ}
MONTH_CODES = {"H": 3, "M": 6, "U": 9, "Z": 12}


def round_tick(price: float, tick: float = 0.25, how: str = "nearest") -> float:
    """Round to a valid price. `how` is nearest, up or down."""
    x = price / tick
    if how == "up":
        return math.ceil(x - 1e-9) * tick
    if how == "down":
        return math.floor(x + 1e-9) * tick
    return math.floor(x + 0.5) * tick


def is_spread(symbol: str) -> bool:
    return "-" in symbol


def expiry_year(symbol: str, first_seen_year: int) -> int:
    """Resolve the one-digit year. NQH3 is both March 2013 and March 2023."""
    digit = int(symbol[-1])
    year = first_seen_year - first_seen_year % 10 + digit
    return year if year >= first_seen_year else year + 10


def net_micro_equiv(positions: dict[str, int]) -> int:
    """Joint signed NQ+MNQ exposure. The two are one risk, not two."""
    return sum(q * INSTRUMENTS[r].micro_equiv for r, q in positions.items())
