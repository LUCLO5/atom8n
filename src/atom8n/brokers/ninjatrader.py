"""NinjaTrader 8 order-file (OIF) adapter, SIMULATION ACCOUNTS ONLY.

NinjaTrader is on Lucid's supported-platform list. NinjaTrader documents the file interface at
https://ninjatrader.com/support/helpguides/nt8/order_instruction_files_oif.htm
  PLACE;<ACCOUNT>;<INSTRUMENT>;<ACTION>;<QTY>;<ORDER TYPE>;[LIMIT PRICE];[STOP PRICE];<TIF>;[OCO ID];[ORDER ID];[STRATEGY];[STRATEGY ID]
  CANCEL;;;;;;;;;;<ORDER ID>;;[STRATEGY ID]
  FLATTENEVERYTHING;;;;;;;;;;;;
Not tested against a running NinjaTrader. Position read-back is not implemented, so the health check
fails and the risk manager will refuse new orders until someone builds and verifies it.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..fills import Kind
from ..risk import ApprovedOrder, RiskManager
from .base import Fill

SIM_PREFIXES = ("Sim", "Playback")
TYPES = {Kind.MARKET: "MARKET", Kind.STOP: "STOPMARKET", Kind.LIMIT: "LIMIT", Kind.STOP_LIMIT: "STOPLIMIT"}


class NinjaTraderFileBroker:
    def __init__(self, incoming: Path, account: str, contract: str, risk: RiskManager) -> None:
        if not account.startswith(SIM_PREFIXES):
            raise PermissionError(f"account '{account}' is not a NinjaTrader simulation account")
        self.incoming, self.account, self.contract, self.risk = incoming, account, contract, risk
        self._n = 0

    @staticmethod
    def place_line(account: str, contract: str, oid: str, o: ApprovedOrder) -> str:
        q = o.request
        lim = f"{q.price if q.kind == Kind.LIMIT else q.limit:.2f}" if q.kind in (Kind.LIMIT, Kind.STOP_LIMIT) else ""
        stp = f"{q.price:.2f}" if q.kind in (Kind.STOP, Kind.STOP_LIMIT) else ""
        act = "BUY" if q.side > 0 else "SELL"
        return f"PLACE;{account};{contract};{act};{o.qty};{TYPES[Kind(q.kind)]};{lim};{stp};DAY;;{oid};;"

    @staticmethod
    def protective_line(account: str, contract: str, oid: str, o: ApprovedOrder) -> str:
        act = "SELL" if o.request.side > 0 else "BUY"
        return f"PLACE;{account};{contract};{act};{o.qty};STOPMARKET;;{o.request.stop:.2f};DAY;{oid};{oid}-S;;"

    def _write(self, line: str) -> None:
        self._n += 1
        tmp = self.incoming.parent / f".oif{os.getpid()}_{self._n}.tmp"
        tmp.write_text(line + "\n")
        tmp.replace(self.incoming / f"oif{os.getpid()}_{self._n}.txt")  # move, never copy, per the vendor's warning

    def submit(self, order_id: str, order: ApprovedOrder) -> bool:
        if not self.risk.redeem(order):
            raise PermissionError("order was not approved by the risk manager")
        self._write(self.place_line(self.account, self.contract, order_id, order))
        return True

    def cancel(self, order_id: str) -> None:
        self._write(f"CANCEL;;;;;;;;;;{order_id};;")

    def flatten(self, slot: int, reason: str = "flatten") -> list[Fill]:
        self._write("FLATTENEVERYTHING;;;;;;;;;;;;")
        return []

    def positions(self) -> dict[str, int]:
        raise NotImplementedError("position read-back is not implemented or verified")

    def healthy(self) -> bool:
        return False
