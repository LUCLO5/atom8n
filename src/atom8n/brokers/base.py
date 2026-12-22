"""Broker interface. Adapters may only claim abilities their vendor documents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..risk import ApprovedOrder


@dataclass(frozen=True)
class Fill:
    order_id: str
    root: str
    side: int
    qty: int
    price: float
    raw: float
    kind: str  # entry | stop | target | signal | time | flatten
    slot: int
    fee: float


class Broker(Protocol):
    def submit(self, order_id: str, order: ApprovedOrder) -> bool: ...
    def cancel(self, order_id: str) -> None: ...
    def positions(self) -> dict[str, int]: ...
    def flatten(self, slot: int, reason: str) -> list[Fill]: ...
    def healthy(self) -> bool: ...
