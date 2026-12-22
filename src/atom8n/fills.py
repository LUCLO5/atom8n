"""Bar-level fill rules. Every ambiguity resolves against us.

* A stop fills at the worse of its price and the bar open (gaps are paid in full).
* A limit fills only when price trades THROUGH it by a tick, and never at a better price.
* If one bar touches both stop and target, the stop happened first.
"""

from __future__ import annotations

from enum import IntEnum

TICK = 0.25


class Kind(IntEnum):
    MARKET = 0
    STOP = 1
    LIMIT = 2
    STOP_LIMIT = 3


def fill_price(
    kind: int, side: int, o: float, h: float, l: float, price: float = 0.0, limit: float = 0.0,
    triggered: bool = False,
) -> tuple[float | None, bool]:
    """Return (raw fill price before slippage or None, whether a stop-limit is now triggered)."""
    if not o == o:  # NaN: no trade printed this minute, so nothing can fill
        return None, triggered
    if kind == Kind.MARKET:
        return o, False
    if kind == Kind.STOP:
        if side > 0:
            return (max(o, price), False) if h >= price else (None, False)
        return (min(o, price), False) if l <= price else (None, False)
    if kind == Kind.LIMIT:
        hit = l <= price - TICK if side > 0 else h >= price + TICK
        return (price, False) if hit else (None, False)
    was = triggered
    triggered = triggered or (h >= price if side > 0 else l <= price)
    if not triggered:
        return None, False
    if not was:  # trigger bar: fill only if the triggering print itself is inside the limit
        px = max(o, price) if side > 0 else min(o, price)
        if (px <= limit) if side > 0 else (px >= limit):
            return px, True
        return None, True
    hit = l <= limit - TICK if side > 0 else h >= limit + TICK
    return (limit if hit else None), True
