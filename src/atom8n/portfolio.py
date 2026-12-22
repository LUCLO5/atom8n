"""Portfolio construction: which requests go forward when several strategies fire together."""

from __future__ import annotations

from .risk import OrderRequest


def select(requests: list[OrderRequest], priority: dict[str, int]) -> list[OrderRequest]:
    """NQ and MNQ are one exposure. Opposing market requests cancel out; otherwise best-ranked goes first."""
    now = [r for r in requests if r.kind == 0]
    rest = [r for r in requests if r.kind != 0]
    if {r.side for r in now} == {1, -1}:
        now = []
    return sorted(now, key=lambda r: priority.get(r.strategy, 99)) + rest
