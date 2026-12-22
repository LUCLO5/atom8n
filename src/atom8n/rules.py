"""LucidPro account state machine. Knows nothing about strategies."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .config import ConfigError, load_yaml


class Phase(StrEnum):
    EVAL = "evaluation"
    FUNDED = "funded"


class Status(StrEnum):
    ACTIVE = "active"
    PASSED = "passed"
    FAILED = "failed"


@dataclass(frozen=True)
class RuleSet:
    raw: dict[str, Any]

    @staticmethod
    def load(name: str = "lucidpro50k.yaml") -> RuleSet:
        cfg = load_yaml(name)
        for key, r in cfg["rules"].items():
            if r.get("status") not in ("VERIFIED", "UNVERIFIED") or r.get("source") not in cfg["sources"]:
                raise ConfigError(f"rule '{key}' needs a status and a known source")
        return RuleSet(cfg)

    def __getitem__(self, key: str) -> Any:
        return self.raw["rules"][key]["value"]

    @property
    def start(self) -> float:
        return float(self.raw["start_balance"])

    def unverified(self) -> list[str]:
        return [k for k, r in self.raw["rules"].items() if r["status"] != "VERIFIED"]

    def override(self, **kw: Any) -> RuleSet:
        rules = {k: dict(v) for k, v in self.raw["rules"].items()}
        for k, v in kw.items():
            if k not in rules:
                raise ConfigError(f"unknown rule {k}")
            rules[k]["value"] = v
        return RuleSet({**self.raw, "rules": rules})


@dataclass
class Account:
    rules: RuleSet
    phase: Phase = Phase.EVAL
    balance: float = 0.0
    floor: float = 0.0
    peak_eod: float = 0.0
    day_start: float = 0.0
    dll: float | None = None
    locked_today: bool = False
    status: Status = Status.ACTIVE
    fail_reason: str = ""
    cycle_days: list[float] = field(default_factory=list)
    payouts: list[float] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    worst_equity_dd: float = 0.0
    worst_eod_dd: float = 0.0
    _peak_equity: float = 0.0

    def __post_init__(self) -> None:
        if self.balance == 0.0:
            s = self.rules.start
            self.balance = self.peak_eod = self.day_start = self._peak_equity = s
            self.floor = s - self.rules["max_loss_limit"]
            self.dll = float(self.rules["daily_loss_limit"]) if self.rules["daily_loss_limit_enabled"] else None

    @property
    def buffer(self) -> float:
        """Dollars left before the account dies. This, not $50,000, is the capital at risk."""
        return self.balance - self.floor

    def day_loss(self, equity: float) -> float:
        return self.day_start - equity

    def start_session(self) -> None:
        self.day_start = self.balance
        self.locked_today = False

    def mark(self, unrealized: float) -> bool:
        """Mark to market. Returns True when every position must be flattened now."""
        if self.status is not Status.ACTIVE:
            return True
        equity = self.balance + unrealized
        self._peak_equity = max(self._peak_equity, equity)
        self.worst_equity_dd = max(self.worst_equity_dd, self._peak_equity - equity)
        seen = equity if self.rules["mll_counts_unrealized"] else self.balance
        if seen <= self.floor:
            self._fail(f"max loss limit: {seen:.2f} <= {self.floor:.2f}")
            return True
        seen = equity if self.rules["dll_counts_unrealized"] else self.balance
        if self.dll is not None and self.day_loss(seen) >= self.dll:
            if not self.locked_today:
                self.events.append("daily loss limit")
            self.locked_today = True
            if not self.rules["daily_loss_limit_is_soft"]:
                self._fail("daily loss limit")
            return True
        return False

    def realize(self, pnl: float) -> None:
        """Book net P&L. In the evaluation, reaching the target on closed balance passes."""
        self.balance += pnl
        self.mark(0.0)
        if (
            self.status is Status.ACTIVE
            and self.phase is Phase.EVAL
            and self.balance >= self.rules.start + self.rules["profit_target"]
        ):
            self.status = Status.PASSED

    def end_session(self) -> None:
        """Trail the floor on the closing balance only, and cap it at the locked level."""
        self.cycle_days.append(self.balance - self.day_start)
        self.peak_eod = max(self.peak_eod, self.balance)
        self.worst_eod_dd = max(self.worst_eod_dd, self.peak_eod - self.balance)
        trail = self.peak_eod - self.rules["max_loss_limit"]
        self.floor = max(self.floor, min(trail, self.rules["locked_floor"]))
        if self.dll is not None and self.peak_eod > self.rules["initial_trail_balance"]:
            scaled = self.rules["scaling_dll_fraction"] * (self.peak_eod - self.rules.start)
            self.dll = max(self.dll if self.dll_is_scaled else 0.0, scaled)
            self.dll_is_scaled = True
        if self.status is Status.ACTIVE and self.balance <= self.floor:
            self._fail("closed at or below the trailed floor")

    dll_is_scaled: bool = False

    def payout_available(self) -> float:
        """Largest payout allowed now, or 0. Funded phase only."""
        if self.phase is not Phase.FUNDED or self.status is not Status.ACTIVE:
            return 0.0
        r, profit = self.rules, sum(self.cycle_days)
        if profit < r["payout_min_cycle_profit"]:
            return 0.0
        if max(self.cycle_days, default=0.0) > r["consistency_funded"] * profit + 1e-9:
            return 0.0
        caps = r["payout_caps"]
        cap = caps[min(len(self.payouts), len(caps) - 1)] if caps else float("inf")
        amount = min(cap, self.balance - r["payout_buffer_balance"])
        return amount if amount >= r["payout_min_request"] else 0.0

    def take_payout(self) -> float:
        amt = self.payout_available()
        if amt:
            self.balance -= amt
            self.payouts.append(amt)
            self.cycle_days = []
        return amt

    def _fail(self, why: str) -> None:
        if self.status is Status.ACTIVE:
            self.status, self.fail_reason = Status.FAILED, why
            self.events.append(why)
