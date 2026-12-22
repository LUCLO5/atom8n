"""Execution cost model: one formula shared by research, simulation and paper trading."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import load_yaml
from .instruments import INSTRUMENTS


@dataclass(frozen=True)
class CostModel:
    name: str
    root: str
    slip_ticks_min: int
    slip_bps: float
    extra_ticks: int
    fee_side: float

    @staticmethod
    def load(name: str = "baseline", root: str = "MNQ") -> CostModel:
        c = load_yaml("costs.yaml")[name]
        fee = load_yaml("lucidpro50k.yaml")["rules"]["commission_per_side"]["value"][root]
        return CostModel(
            name, root, c["slip_ticks_min"], c["slip_bps"], c["mnq_extra_ticks"] if root == "MNQ" else 0,
            fee + c["extra_fee_per_side"][root],
        )

    def slip(self, price):  # type: ignore[no-untyped-def]
        """Points lost per market or stop fill, rounded up to a whole tick."""
        t = INSTRUMENTS[self.root].tick
        ticks = np.ceil(np.maximum(self.slip_ticks_min, self.slip_bps * 1e-4 * np.asarray(price) / t) - 1e-9)
        out = (ticks + self.extra_ticks) * t
        return float(out) if np.ndim(out) == 0 else out

    def round_trip_points(self, price, slip_sides):  # type: ignore[no-untyped-def]
        """All-in cost in points per contract, commissions included."""
        return self.slip(price) * slip_sides + 2 * self.fee_side / INSTRUMENTS[self.root].multiplier
