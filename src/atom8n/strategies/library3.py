"""Round 3 library. Each strategy belongs to one pre-registered experiment."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..calendar import MINUTES, RTH_OPEN, slot
from ..data import Sessions
from ..features import N_RTH, Features, ffill_rows, lagged_mean
from ..fills import TICK, Kind
from .bars import bars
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


# ---- batch B: combine many weak signals; cap the winners ---------------------------------------------------
CONTINUATION = (
    "orb", "orb_candle", "orb_vol", "noise_area", "vwap_trend", "ma_trend", "donchian", "atr_momentum", "squeeze", "prior_day_break",
    "overnight_break", "opening_drive", "pullback", "trend_aligned_orb", "multi_horizon", "lunch_break", "mtf_align", "kama_trend",
    "vol_momentum", "trend_accel", "orb_retest", "consolidation", "adx_trend", "regression_pullback", "stoch_pullback", "trend_vote",
    "keltner_squeeze", "multiday_break", "compression_day", "vol_shift", "close_anchor_break", "vol_burst", "vol_cluster_orb", "acceptance",
    "ib_extension", "swing_structure", "morning_persistence", "quiet_open",
)
CHECKS = (59, 119, 179)  # cash minutes: 9:30, 10:30 and 11:30 CT


def _book(s: Sessions, f: Features) -> np.ndarray:
    """Net position of all 38 earlier continuation rules at each check, first setting of each. None is picked for its results."""
    b = f.__dict__.get("_rule_book")
    if b is None:
        from ..kernel import simulate
        from .library import LIBRARY
        from .library2 import LIBRARY2

        rules = {x.name: x for x in [*LIBRARY, *LIBRARY2]}
        b = np.zeros((len(s), len(CHECKS)))
        for name in CONTINUATION:
            x = rules[name]
            tr = simulate(s, x.generate(s, f, x.configs()[0]), x.max_trades)
            for k, q in enumerate(CHECKS):
                on = (tr["in_slot"] <= RTH_OPEN + q) & (tr["out_slot"] > RTH_OPEN + q)
                np.add.at(b[:, k], tr["row"][on], tr["side"][on])
        f.__dict__["_rule_book"] = b
    return b


def rule_consensus(s: Sessions, f: Features, p: P) -> Signals:
    share = _book(s, f) / len(CONTINUATION)
    out = [_at(f, RTH_OPEN + q, np.where(np.abs(share[:, k]) >= p["net_share"], np.sign(share[:, k]), 0), p["stop_atr"], slot(14, 59))
           for k, q in enumerate(CHECKS)]
    return Signals(np.concatenate(out))


def ewmac_blend(s: Sessions, f: Features, p: P) -> Signals:
    """Average of four moving-average crossovers scaled by volatility, as one continuous forecast."""
    b = bars(f, 5)
    d = np.diff(b.c, prepend=b.c[0])
    vol = np.sqrt(np.maximum(bars_ema(d**2, 78), 1e-9))
    fc = np.zeros(len(b.c))
    for fast in (4, 8, 16, 32):
        fc += np.clip((b.ema(fast) - b.ema(4 * fast)) / (vol * np.sqrt(4 * fast)), -2, 2) / 4
    x = b.mat(fc)
    prev = b.mat(np.r_[0.0, fc[:-1]])
    lg, sh = (x > p["threshold"]) & (prev <= p["threshold"]), (x < -p["threshold"]) & (prev >= -p["threshold"])
    r, j = np.nonzero((lg | sh) & b.done & (b.end >= 29) & (b.end < N_RTH - 90))
    side, q = np.where(lg[r, j], 1, -1), b.end[j]
    c = f.rth_c[r, q]
    el, es = np.zeros((len(s), MINUTES), bool), np.zeros((len(s), MINUTES), bool)
    el[:, RTH_OPEN + b.end], es[:, RTH_OPEN + b.end] = x < 0, x > 0
    return Signals(intents(r, RTH_OPEN + q, side, c, directional(side, c - side * p["stop_atr"] * f.atr[r])), el, es)


def bars_ema(x: np.ndarray, n: int) -> np.ndarray:
    from scipy.signal import lfilter

    a = 2 / (n + 1)
    return np.asarray(lfilter([a], [1, a - 1], x, zi=[x[0] * (1 - a)])[0])


def _votes(f: Features, q: int) -> np.ndarray:
    """The five readings of trend_vote, at any cash minute that ends a 15-minute bar."""
    b = bars(f, 15)
    c = f.rth_c[:, q]
    return (np.sign(c - f.rth_open) + np.sign(c - f.vwap[:, q]) + np.sign(c - f.prev_close)
            + np.sign(c - b.px(b.ema(26))[:, (q + 1) // 15 - 1]) + np.sign(c - f.daily_ma(20)))


def vote_bounded(s: Sessions, f: Features, p: P) -> Signals:
    v = _votes(f, 59)
    return Signals(_at(f, RTH_OPEN + 59, np.where(np.abs(v) == 5, np.sign(v), 0), 0.25, slot(14, 59), p["target_r"]))


def vote_hourly(s: Sessions, f: Features, p: P) -> Signals:
    out = []
    for q in (59, 119, 179, 239):
        v = _votes(f, q)
        out.append(_at(f, RTH_OPEN + q, np.where(np.abs(v) == 5, np.sign(v), 0), p["stop_atr"], slot(14, 59), 1.5))
    return Signals(np.concatenate(out))


def afternoon_extreme(s: Sessions, f: Features, p: P) -> Signals:
    q = {"11:30": 179, "12:30": 239}[p["time"]]
    hi, lo, c = f.cummax[:, q], f.cummin[:, q], f.rth_c[:, q]
    loc = (c - lo) / np.maximum(hi - lo, TICK)
    side = np.where(loc > 0.85, 1, np.where(loc < 0.15, -1, 0)) * (hi - lo > 0.5 * f.atr)
    return Signals(_at(f, RTH_OPEN + q, side, 0.15, slot(14, 59), p["target_r"]))


# ---- batch C: a calendar premium known in advance -------------------------------------------------------------
def month_position(dates: np.ndarray) -> np.ndarray:
    """+1, +2, ... from the first exchange day of the month; -1 is the last. Uses the published holiday calendar only."""
    import calendar as cal
    import datetime as dt

    from ..calendar import is_standard_day

    # early closes are trading days too, so only full closures would shift this count; the difference is at most one day
    out = np.zeros(len(dates), int)
    cache: dict[tuple[int, int], list[dt.date]] = {}
    for i, d in enumerate(dates.astype("datetime64[D]").astype(object)):
        key = (d.year, d.month)
        if key not in cache:
            n = cal.monthrange(*key)[1]
            cache[key] = [x for x in (dt.date(*key, j) for j in range(1, n + 1)) if is_standard_day(x)]
        days = cache[key]
        if d in days:
            k = days.index(d)
            out[i] = k + 1 if k < 8 else k - len(days)
    return out


def turn_of_month(s: Sessions, f: Features, p: P) -> Signals:
    m = month_position(s.dates)
    before, after = {"-1 to +3": (1, 3), "-2 to +4": (2, 4)}[p["window"]]
    on = ((m < 0) & (m >= -before)) | ((m > 0) & (m <= after))
    return Signals(_at(f, RTH_OPEN + 4, on.astype(float), p["stop_atr"], slot(14, 59)))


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
C, B = "forecast combination", "bounded winners"
BATCH_B = [
    _s("rule_consensus", "Consensus of 38 continuation rules", C, rule_consensus, dict(net_share=[0.2, 0.35], stop_atr=[0.2, 0.3]),
       "Many weak, partly independent signals beat any one of them, and using all of them avoids choosing winners after the fact.",
       "At 9:30, 10:30 and 11:30 CT, count the positions all 38 earlier continuation rules would hold, first setting of each. Trade the first check where the net is 20% or 35% of them.",
       "ATR stop. Exit 14:59 CT.", "Trend days", history=400),
    _s("ewmac_blend", "Blended crossover forecast", C, ewmac_blend, dict(threshold=[0.5, 1.0], stop_atr=[0.15, 0.25]),
       "Averaging trend speeds removes the choice of a single lookback.", "On 5-minute bars, the mean of four volatility-scaled crossovers (4/16 to 32/128) passes 0.5 or 1.0.",
       "Exit when the forecast changes sign; ATR stop; 14:59 CT.", "Trends of any speed", source="Method: Carver, Systematic Trading (2015)", mx=2),
    _s("vote_bounded", "Trend committee with capped winners", B, vote_bounded, dict(target_r=[1.0, 1.5, 2.0]),
       "If the committee has a real directional edge, it should show in ordinary wins and not only in rare large ones.",
       "Same entry as trend_vote: all five readings agree at 9:30 CT.", "0.25 ATR stop. Target 1R, 1.5R or 2R. Exit 14:59 CT.", "Trend days"),
    _s("vote_hourly", "Hourly trend committee", B, vote_hourly, dict(stop_atr=[0.12, 0.2]),
       "More, smaller, capped trades spread profit across days, which LucidDirect's 20% rule needs.",
       "Unanimous vote at 9:30, 10:30, 11:30 or 12:30 CT, up to three trades a day, one at a time.", "ATR stop. Target 1.5R. Exit 14:59 CT.", "Trend days", mx=3),
    _s("afternoon_extreme", "Afternoon continuation at the extreme", B, afternoon_extreme, dict(time=["11:30", "12:30"], target_r=[0.0, 1.5]),
       "A market that holds its extreme into midday has not found opposing interest.", "Price in the top or bottom 15% of a range over 0.5 ATR at 11:30 or 12:30 CT.",
       "0.15 ATR stop. None or 1.5R target. Exit 14:59 CT.", "Trend days", source="Original; the midday observation came from the counted 2013-2018 exploration"),
]
BATCH_C = [
    _s("turn_of_month", "Turn-of-month premium", "calendar premium", turn_of_month, dict(window=["-1 to +3", "-2 to +4"], stop_atr=[0.3, 0.5]),
       "Salaries and fund flows arrive at month end. The dates are known in advance and the effect was published long before this sample.",
       "Buy at 8:35 CT on the last one or two and first three or four trading days of the month.", "ATR stop. Exit 14:59 CT.", "All",
       source="McConnell & Xu, Equity Returns at the Turn of the Month, FAJ 64(2), 2008"),
]
LIBRARY3: list[Strategy] = [*BATCH_A, *BATCH_B, *BATCH_C]
