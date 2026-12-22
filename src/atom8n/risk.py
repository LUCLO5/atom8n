"""Central risk manager. No order reaches a broker without an approval minted here."""

from __future__ import annotations

import datetime as dt
import math
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .calendar import slot_from_str
from .config import ConfigError, load_yaml
from .instruments import INSTRUMENTS, net_micro_equiv
from .rules import Account, Status


@dataclass(frozen=True)
class RiskConfig:
    max_risk_per_trade: float
    risk_fraction_of_buffer: float
    max_daily_loss: float
    min_buffer: float
    max_micros_total: int
    max_net_micros: int
    max_concurrent_positions: int
    max_trades_per_session: int
    max_consecutive_losses: int
    vol_scale: dict[str, Any]
    max_slippage_points: float
    max_data_age_seconds: float
    min_hold_seconds: int
    no_new_entries_after_ct: str
    flatten_time_ct: str
    blackouts_ct: list[str]

    @staticmethod
    def load(name: str = "risk.yaml", **over: Any) -> RiskConfig:
        c = RiskConfig(**{**load_yaml(name), **over})
        if not 0 < c.risk_fraction_of_buffer <= 0.5:
            raise ConfigError("risk_fraction_of_buffer must be in (0, 0.5]")
        if min(c.max_risk_per_trade, c.max_daily_loss, c.max_net_micros, c.max_micros_total) <= 0:
            raise ConfigError("risk limits must be positive")
        if slot_from_str(c.flatten_time_ct) >= slot_from_str("15:45"):
            raise ConfigError("flatten_time_ct must be earlier than Lucid's 15:45 CT cut-off")
        return c


@dataclass(frozen=True)
class OrderRequest:
    """What a strategy may ask for. It has no size: sizing belongs to the risk manager."""

    strategy: str
    root: str
    side: int
    kind: int
    price: float
    stop: float
    target: float | None
    intent_id: str
    limit: float = 0.0


@dataclass(frozen=True)
class ApprovedOrder:
    request: OrderRequest
    qty: int
    token: str = field(repr=False)


@dataclass
class MarketState:
    slot: int
    last_price: float
    atr_pct: float = 0.0
    data_age_seconds: float = 0.0
    connected: bool = True
    reconciled: bool = True
    date: str = ""


class RiskManager:
    def __init__(self, cfg: RiskConfig, kill_file: Path | None = None) -> None:
        self.cfg = cfg
        self.kill_file = kill_file
        self.halted = ""
        self.trades_today = 0
        self.losses_in_row = 0
        self._secret = secrets.token_hex(16)
        self._issued: dict[str, str] = {}
        self._seen: set[str] = set()

    # ---- session bookkeeping -------------------------------------------------
    def start_session(self) -> None:
        self.trades_today = 0
        self.losses_in_row = 0

    def on_entry(self) -> None:
        self.trades_today += 1

    def on_exit(self, pnl: float) -> None:
        self.losses_in_row = self.losses_in_row + 1 if pnl < 0 else 0

    def halt(self, why: str) -> None:
        """Latches until a person clears it."""
        self.halted = self.halted or why

    def killed(self) -> bool:
        return bool(self.halted) or (self.kill_file is not None and self.kill_file.exists())

    # ---- sizing ----------------------------------------------------------------
    def size(self, acct: Account, root: str, stop_points: float, cost_points: float, atr_pct: float,
             equity: float | None = None) -> int:
        """Contracts from the remaining loss capacity, never from the nominal $50,000."""
        eq = acct.balance if equity is None else equity
        buf = eq - acct.floor
        room_today = self.cfg.max_daily_loss - acct.day_loss(eq)
        if acct.dll is not None:
            room_today = min(room_today, acct.dll - acct.day_loss(eq))
        budget = min(self.cfg.max_risk_per_trade, self.cfg.risk_fraction_of_buffer * buf, room_today)
        vs = self.cfg.vol_scale
        if vs["enabled"] and atr_pct > 0:
            budget *= min(1.0, max(vs["floor"], vs["reference_atr_pct"] / atr_pct))
        per = (stop_points + cost_points) * INSTRUMENTS[root].multiplier
        if not (budget > 0 and per > 0 and math.isfinite(per)):
            return 0
        return min(int(budget // per), self.cfg.max_net_micros // INSTRUMENTS[root].micro_equiv)

    # ---- approval ----------------------------------------------------------------
    def review(self, req: OrderRequest, acct: Account, mkt: MarketState, positions: dict[str, int],
               cost_points: float, unrealized: float = 0.0) -> tuple[ApprovedOrder | None, str]:
        """Approve and size, or explain the refusal. Unknown state always means no."""
        c = self.cfg
        ref = mkt.last_price if req.kind == 0 else req.price
        checks: list[tuple[bool, str]] = [
            (self.killed(), f"kill switch: {self.halted or 'kill file present'}"),
            (not mkt.connected, "broker disconnected"),
            (not mkt.reconciled, "positions not reconciled"),
            (not math.isfinite(mkt.last_price) or mkt.last_price <= 0, "no valid market price"),
            (not mkt.data_age_seconds <= c.max_data_age_seconds, "stale market data"),
            (acct.status is not Status.ACTIVE, f"account {acct.status}"),
            (acct.locked_today, "daily loss limit lock"),
            (req.root not in INSTRUMENTS, "unknown instrument"),
            (req.side not in (1, -1), "bad side"),
            (req.intent_id in self._seen, "duplicate order"),
            (mkt.slot >= slot_from_str(c.no_new_entries_after_ct), "too late in session"),
            (self._blackout(mkt), "news blackout"),
            (acct.balance + unrealized - acct.floor < c.min_buffer, "drawdown buffer too small"),
            (acct.day_loss(acct.balance + unrealized) >= c.max_daily_loss, "internal daily loss stop"),
            (self.trades_today >= c.max_trades_per_session, "trade count limit"),
            (self.losses_in_row >= c.max_consecutive_losses, "consecutive loss limit"),
            (sum(1 for q in positions.values() if q) >= c.max_concurrent_positions, "position limit"),
            (not math.isfinite(req.stop) or req.side * (ref - req.stop) <= 0, "missing or wrong-side stop"),
            (cost_points > c.max_slippage_points, "expected slippage too high"),
        ]
        for bad, why in checks:
            if bad:
                return None, why
        qty = self.size(acct, req.root, abs(ref - req.stop), cost_points, mkt.atr_pct, acct.balance + unrealized)
        eq = INSTRUMENTS[req.root].micro_equiv
        net = net_micro_equiv(positions)
        while qty > 0 and abs(net + req.side * qty * eq) > c.max_net_micros:
            qty -= 1
        gross = sum(abs(q) * INSTRUMENTS[r].micro_equiv for r, q in positions.items())
        while qty > 0 and gross + qty * eq > c.max_micros_total:
            qty -= 1
        if qty < 1:
            return None, "size rounds to zero: stop too wide for remaining risk"
        self._seen.add(req.intent_id)
        token = secrets.token_hex(16)
        self._issued[token] = req.intent_id
        return ApprovedOrder(req, qty, token), "approved"

    def redeem(self, order: object) -> bool:
        """Brokers call this. An order not minted here, or used twice, is refused."""
        if not isinstance(order, ApprovedOrder):
            return False
        return self._issued.pop(order.token, None) == order.request.intent_id

    def _blackout(self, m: MarketState) -> bool:
        for b in self.cfg.blackouts_ct:
            day, span = b.split(" ")
            a, z = span.split("/")
            if day == m.date and slot_from_str(a) <= m.slot <= slot_from_str(z):
                return True
        return False


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.UTC)
