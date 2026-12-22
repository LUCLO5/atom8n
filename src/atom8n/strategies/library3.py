"""Round 3 library. Each strategy belongs to one pre-registered experiment."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..calendar import RTH_OPEN, slot
from ..data import Sessions
from ..features import Features, ffill_rows, lagged_mean
from ..fills import TICK, Kind
from .base import Signals, Strategy, directional, dn, intents, up

P = dict[str, Any]
nan = np.nan
PRE_OPEN = slot(8, 25)  # flat before the cash open


def tick(x: Any) -> Any:
    return np.round(np.asarray(x) * 4) / 4


def night(f: Features) -> dict[str, np.ndarray]:
    """Overnight price, running VWAP and its deviation, all since the 17:00 CT open."""
    c = f.__dict__.get("_night")
    if c is None:
        s = f.s
        n = slice(0, RTH_OPEN)
        px = ffill_rows(s.c[:, n])
        tp, v = np.nan_to_num((s.h[:, n] + s.l[:, n] + s.c[:, n]) / 3), s.v[:, n].astype(float)
        cv = np.maximum(np.cumsum(v, 1), 1)
        vw = np.where(np.cumsum(v, 1) > 0, np.cumsum(tp * v, 1) / cv, nan)
        ref = np.nan_to_num(f.prev_close)[:, None]
        d = np.where(v > 0, tp - ref, 0.0)
        sd = np.sqrt(np.maximum(np.cumsum(d * d * v, 1) / cv - (np.cumsum(d * v, 1) / cv) ** 2, 0))
        c = f.__dict__["_night"] = {"px": px, "vwap": vw, "sd": sd}
    return c


def _range(s: Sessions, a: int, z: int) -> tuple[np.ndarray, np.ndarray]:
    return np.fmax.reduce(s.h[:, a:z], axis=1), np.fmin.reduce(s.l[:, a:z], axis=1)


def _bracket(f: Features, r: np.ndarray, q: int, hi: np.ndarray, lo: np.ndarray, stop: np.ndarray, target_r: float, expiry: int,
             exit_slot: int) -> np.ndarray:
    out = []
    for side, lv in ((1, up(hi) + TICK), (-1, dn(lo) - TICK)):
        st = directional(side, lv - side * stop)
        tg = tick(lv + side * target_r * np.abs(lv - st)) if target_r else nan
        out.append(intents(r, q, side, lv, st, kind=Kind.STOP, target=tg, expiry=expiry, exit_slot=exit_slot, oco=r))
    return np.concatenate(out)


def _at(f: Features, q: int, side: np.ndarray, stop_atr: float, exit_slot: int, target_r: float = 0.0) -> np.ndarray:
    side = np.nan_to_num(side)
    c = f.s.c[:, q]
    r = np.flatnonzero((side != 0) & np.isfinite(c))
    st = directional(side[r], c[r] - side[r] * stop_atr * f.atr[r])
    tg = tick(c[r] + side[r] * target_r * np.abs(c[r] - st)) if target_r else nan
    return intents(r, q, side[r], c[r], st, target=tg, exit_slot=exit_slot)


# ---- batch A: sessions nobody has tested ----------------------------------------------------------------
def euro_orb(s: Sessions, f: Features, p: P) -> Signals:
    a, z = slot(2, 0), slot(2, 0) + p["minutes"]
    hi, lo = _range(s, a, z)
    r = np.flatnonzero(np.isfinite(hi - lo) & (hi > lo))
    w = np.maximum(hi - lo, 0.05 * f.atr)[r]
    return Signals(_bracket(f, r, z - 1, hi[r], lo[r], w, p["target_r"], slot(6, 30), PRE_OPEN))


def asia_break(s: Sessions, f: Features, p: P) -> Signals:
    z = slot(2, 0)
    hi, lo = _range(s, 0, z)
    r = np.flatnonzero(hi - lo < p["max_range"] * f.atr)
    return Signals(_bracket(f, r, z - 1, hi[r], lo[r], 0.12 * f.atr[r], p["target_r"], slot(6, 30), PRE_OPEN))


def euro_follow(s: Sessions, f: Features, p: P) -> Signals:
    n = night(f)["px"]
    m = (n[:, slot(3, 0) - 1] - n[:, slot(2, 0) - 1]) / f.atr
    ex = {"5:00": slot(5, 0), "8:25": PRE_OPEN}[p["exit"]]
    return Signals(_at(f, slot(3, 0) - 1, np.where(np.abs(m) > 0.05, np.sign(m), 0), p["stop_atr"], ex))


def premarket_vote(s: Sessions, f: Features, p: P) -> Signals:
    q = slot(7, 0) - 1
    n = night(f)
    c = n["px"][:, q]
    v = (np.sign(c - n["px"][:, 0]) + np.sign(c - n["vwap"][:, q]) + np.sign(c - f.prev_close) + np.sign(c - f.daily_ma(20))
         + np.sign(c - n["px"][:, q - 60]))
    ex = {"8:25": PRE_OPEN, "10:00": slot(10, 0)}[p["exit"]]
    return Signals(_at(f, q, np.where(np.abs(v) == 5, np.sign(v), 0), p["stop_atr"], ex))


def macro_release(s: Sessions, f: Features, p: P) -> Signals:
    """Size of the 7:30-7:35 CT move against its own 20-day norm. No calendar is used."""
    a, q = slot(7, 30), slot(7, 35) - 1
    n = night(f)["px"]
    m = (n[:, q] - n[:, a - 1]) / f.prev_close
    big = np.abs(m) > p["burst"] * lagged_mean(np.abs(m), 20)
    side = np.where(big, np.sign(m), 0) * (1 if p["mode"] == "follow" else -1)
    return Signals(_at(f, q, side, 0.12, PRE_OPEN))


def asia_reversion(s: Sessions, f: Features, p: P) -> Signals:
    n = night(f)
    e = np.arange(slot(19, 0) - 1, slot(1, 0), 5)
    with np.errstate(all="ignore"):
        z = (n["px"] - n["vwap"])[:, e] / n["sd"][:, e]
    out = np.abs(z) >= p["z"]
    prev = np.c_[np.zeros(len(s), bool), out[:, :-1]]
    r, j = np.nonzero(out & ~prev & (np.abs((n["px"] - n["vwap"])[:, e]) > 0.05 * f.atr[:, None]))
    q = e[j]
    c, side = s.c[r, q], -np.sign(z[r, j])
    st = directional(side, c - side * p["stop_atr"] * f.atr[r])
    return Signals(intents(r, q, side, c, st, target=tick(n["vwap"][r, q]), exit_slot=slot(2, 0)))


N = "session diversification"


def _s(name: str, title: str, fam: str, fn: Any, grid: P, why: str, entry: str, exits: str, regime: str, *, source: str = "Original",
       mx: int = 1, proxy: str = "", history: int = 160) -> Strategy:
    return Strategy(name, title, "original", fn, grid, source, why, "", mx, fam, entry, exits, regime, proxy, history)


BATCH_A = [
    _s("euro_orb", "European opening range breakout", N, euro_orb, dict(minutes=[30, 60], target_r=[0.0, 1.5]),
       "European cash flow sets a direction that US-hours rules never see. Overnight ranges are small, so stops fit a $2,000 account.",
       "Stop orders one tick beyond the first 30 or 60 minutes from 2:00 CT, valid to 6:30 CT.", "Stop one range width away; none or 1.5R target; flat 8:25 CT.", "Active European mornings"),
    _s("asia_break", "Asian range breakout in Europe", N, asia_break, dict(max_range=[0.25, 0.4], target_r=[0.0, 2.0]),
       "A tight Asian session stores orders that Europe releases.", "If the 17:00-2:00 CT range is under 0.25 or 0.4 ATR, stop orders beyond it from 2:00 to 6:30 CT.",
       "0.12 ATR stop; none or 2R target; flat 8:25 CT.", "Quiet nights before active mornings"),
    _s("euro_follow", "First European hour continuation", N, euro_follow, dict(stop_atr=[0.1, 0.15], exit=["5:00", "8:25"]),
       "The first hour of the larger session shows which side has to trade.", "At 3:00 CT, follow the 2:00-3:00 move if it exceeds 0.05 ATR.", "ATR stop; exit 5:00 or 8:25 CT.", "Directional European mornings"),
    _s("premarket_vote", "Pre-market trend committee", N, premarket_vote, dict(stop_atr=[0.12, 0.2], exit=["8:25", "10:00"]),
       "If agreement among trend readings carries information at 9:30 it should do so earlier, where the stop is cheaper.",
       "At 7:00 CT, price against the session open, session VWAP, prior cash close, 20-day average and one hour ago must all agree.", "ATR stop; exit 8:25 or 10:00 CT.", "Trending nights"),
    _s("macro_release", "Reaction to 7:30 CT releases", N, macro_release, dict(burst=[3.0, 5.0], mode=["follow", "fade"]),
       "US data lands at 7:30 CT. A shock that large takes longer than five minutes to absorb, or overshoots.", "At 7:35 CT, if the five-minute move is 3 or 5 times its 20-day norm.",
       "0.12 ATR stop; flat 8:25 CT.", "Release days", proxy="Releases are inferred from the size of the move. No news calendar is used."),
    _s("asia_reversion", "Quiet-hours reversion", N, asia_reversion, dict(z=[2.0, 2.5], stop_atr=[0.06, 0.1]),
       "Fades failed in cash hours, where information arrives. In Asian hours little arrives, so stretches should be liquidity noise.",
       "From 19:00 to 1:00 CT, fade a close 2 or 2.5 deviations from session VWAP.", "Target VWAP; ATR stop; flat 2:00 CT.", "Quiet nights", mx=2),
]
LIBRARY3: list[Strategy] = [*BATCH_A]
