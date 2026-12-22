"""Protocol v2 library: 46 further hypotheses, registered before testing.

Bars cannot show order flow, resting liquidity or who is trading. Where a rule leans on such an idea it
uses a price/volume PROXY and says so.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..calendar import RTH_CLOSE, RTH_OPEN, slot
from ..data import Sessions
from ..features import N_RTH, Features, lagged_mean
from ..fills import TICK, Kind
from .bars import Bars, bars, day_stat, fill, lag, pre_open, roll, session_vwap
from .base import EXIT, Signals, Strategy, directional, dn, intents, up
from .library import _bracket, _or

P = dict[str, Any]
nan = np.nan


def tick(x: Any) -> Any:
    return np.round(np.asarray(x) * 4) / 4


def market(f: Features, r: np.ndarray, q: np.ndarray, side: np.ndarray, stop_pts: Any, target_r: float = 0.0, target: Any = None,
           trail: Any = nan, hold: int = 0, px: np.ndarray | None = None) -> np.ndarray:
    """Market orders at the close of cash-session minute q."""
    px = f.rth_c[r, q] if px is None else px
    st = directional(side, px - side * stop_pts)
    if target is None:
        target = tick(px + side * target_r * np.abs(px - st)) if target_r else nan
    ex = np.minimum(RTH_OPEN + q + 1 + hold, EXIT) if hold else EXIT
    return intents(r, RTH_OPEN + q, side, px, st, target=target, trail=trail, exit_slot=ex)


def on_bars(f: Features, b: Bars, lg: np.ndarray, sh: np.ndarray, stop_atr: float, target_r: float = 0.0, a: int = 0, z: int = 60,
            onset: bool = True, **kw: Any) -> np.ndarray:
    """Fire when a condition switches on at a completed bar between minute a and z minutes before the close."""
    lg, sh = np.asarray(lg, bool).reshape(b.shape), np.asarray(sh, bool).reshape(b.shape)
    if onset:
        pl, ps = (np.r_[False, x.ravel()[:-1]].reshape(b.shape) for x in (lg, sh))
        lg, sh = lg & ~pl, sh & ~ps
    use = (b.end >= a) & (b.end < N_RTH - z)
    r, j = np.nonzero((lg ^ sh) & b.done & use)
    side = np.where(lg[r, j], 1, -1)
    return market(f, r, b.end[j], side, stop_atr * f.atr[r], target_r, **kw)


def at_time(f: Features, q: int, side: np.ndarray, stop_atr: float, **kw: Any) -> np.ndarray:
    side = np.nan_to_num(side)
    r = np.flatnonzero(side != 0)
    return market(f, r, np.full(len(r), q), side[r], stop_atr * f.atr[r], **kw)


# ---- trend and momentum ---------------------------------------------------------------------------
def mtf_align(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 5)
    i = np.arange(len(b.c))
    lg, sh = b.c > b.ema(20), b.c < b.ema(20)
    for k in (15, 30):
        e = bars(f, k).ema(10)
        sl = np.sign(np.diff(e, prepend=e[0]))
        j = (i + 1) // (k // 5) - 1  # last completed higher-timeframe bar
        v = np.where(j >= 0, sl[np.maximum(j, 0)], 0)
        lg, sh = lg & (v > 0), sh & (v < 0)
    return Signals(on_bars(f, b, lg, sh, p["stop_atr"], p["target_r"], a=30))


def kama_trend(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 15)
    k, er = b.kama(), b.efficiency(10)
    x = on_bars(f, b, (b.c > k) & (er > p["er_min"]), (b.c < k) & (er > p["er_min"]), p["stop_atr"])
    return Signals(x)


def vol_momentum(s: Sessions, f: Features, p: P) -> Signals:
    b, n = bars(f, 15), p["bars"]
    r = np.diff(np.log(b.c), prepend=np.log(b.c[0]))
    z = roll(np.sum, r, n) / np.maximum(roll(np.std, r, 104) * np.sqrt(n), 1e-9)
    return Signals(on_bars(f, b, z > 1.5, z < -1.5, p["stop_atr"]))


def trend_accel(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 5)
    a, c = b.slope(12)[0], b.slope(36)[0]
    return Signals(on_bars(f, b, (a > 1.5 * c) & (c > 0), (a < 1.5 * c) & (c < 0), p["stop_atr"], p["target_r"], a=59))


def orb_retest(s: Sessions, f: Features, p: P) -> Signals:
    """First 5-minute close beyond the 30-minute range, then a resting limit back at the broken edge."""
    b = bars(f, 5)
    hi, lo = _or(f, 30)
    pad = 0.05 * f.atr
    lg, sh = b.C > (hi + pad)[:, None], b.C < (lo - pad)[:, None]
    use = (b.end >= 34) & (b.end < 210)
    hit = (lg | sh) & use & b.done
    r = np.flatnonzero(hit.any(1))
    j = hit[r].argmax(1)
    side = np.where(lg[r, j], 1, -1)
    px = np.where(side > 0, up(hi[r]), dn(lo[r]))
    st = directional(side, px - side * p["stop_atr"] * f.atr[r])
    return Signals(intents(r, RTH_OPEN + b.end[j], side, px, st, kind=Kind.LIMIT, expiry=slot(12, 30),
                           target=tick(px + side * p["target_r"] * np.abs(px - st))))


def consolidation(s: Sessions, f: Features, p: P) -> Signals:
    """Morning trend, a tight hour, then a stop order in the trend's direction."""
    b = bars(f, 5)
    hh = np.lib.stride_tricks.sliding_window_view(b.H, 12, axis=1).max(2)
    ll = np.lib.stride_tricks.sliding_window_view(b.L, 12, axis=1).min(2)
    e = b.end[11:]
    move = b.C[:, 11:] - f.rth_open[:, None]
    atr = f.atr[:, None]
    ok = (np.abs(move) > 0.4 * atr) & (hh - ll < p["tight"] * atr) & (e >= 119) & (e < 300) & b.done[:, 11:]
    r = np.flatnonzero(ok.any(1))
    j = ok[r].argmax(1)
    side = np.sign(move[r, j])
    h, l = hh[r, j], ll[r, j]
    px = np.where(side > 0, up(h) + TICK, dn(l) - TICK)
    st = np.where(side > 0, dn(l), up(h))
    tg = tick(px + side * p["target_r"] * np.abs(px - st)) if p["target_r"] else nan
    return Signals(intents(r, RTH_OPEN + e[j], side, px, st, kind=Kind.STOP, expiry=slot(14, 15), target=tg))


def exhaustion(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 15)
    rs = b.mat(lag(b.rsi(7)))
    ext = (b.C - f.rth_open[:, None]) / f.atr[:, None]
    sh = (rs > p["rsi"]) & (ext > 0.5) & (b.C < b.O)
    lg = (rs < 100 - p["rsi"]) & (ext < -0.5) & (b.C > b.O)
    use = (b.end >= 44) & (b.end < N_RTH - 60)
    r, j = np.nonzero((lg | sh) & use & b.done)
    side = np.where(lg[r, j], 1, -1)
    ph, pl = np.maximum(b.H[r, j], b.H[r, j - 1]), np.minimum(b.L[r, j], b.L[r, j - 1])
    d = np.where(side > 0, b.C[r, j] - pl, ph - b.C[r, j]) + 0.03 * f.atr[r]
    return Signals(market(f, r, b.end[j], side, d, p["target_r"]))


def adx_trend(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 15)
    a, pl, mi = b.adx(14)
    return Signals(on_bars(f, b, (a > p["adx"]) & (pl > mi), (a > p["adx"]) & (mi > pl), p["stop_atr"]))


def regression_pullback(s: Sessions, f: Features, p: P) -> Signals:
    """Buy a dip below a rising regression line; sell a pop above a falling one."""
    b = bars(f, 5)
    sl, fit, sd = b.slope(p["bars"])
    z = (b.c - fit) / np.maximum(sd, 1e-9)
    strong = np.abs(sl) * p["bars"] > 0.3 * np.repeat(f.atr / f.roll_factor, b.shape[1])
    x = on_bars(f, b, (sl > 0) & (z < -p["dip"]) & strong, (sl < 0) & (z > p["dip"]) & strong, 0.2, 2.0, a=59)
    return Signals(x)


def stoch_pullback(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 15)
    hh, ll = roll(np.max, b.h, 14), roll(np.min, b.l, 14)
    k = 100 * (b.c - ll) / np.maximum(hh - ll, 1e-9)
    k1 = lag(k)
    t = np.sign(f.prev_close - f.daily_ma(50))[:, None]
    lg = b.mat((k > 20) & (k1 <= 20)) & (t > 0)
    sh = b.mat((k < 80) & (k1 >= 80)) & (t < 0)
    return Signals(on_bars(f, b, lg, sh, p["stop_atr"], p["target_r"], a=14, onset=False))


def trend_vote(s: Sessions, f: Features, p: P) -> Signals:
    """Five simple trend readings vote; trade only on near-unanimity."""
    q = {"9:30": 59, "10:30": 119}[p["time"]]
    b = bars(f, 15)
    j = (q + 1) // 15 - 1
    c = f.rth_c[:, q]
    v = (np.sign(c - f.rth_open) + np.sign(c - f.vwap[:, q]) + np.sign(c - f.prev_close)
         + np.sign(c - b.px(b.ema(26))[:, j]) + np.sign(c - f.daily_ma(20)))
    return Signals(at_time(f, q, np.where(np.abs(v) >= p["votes"], np.sign(v), 0), 0.25))


# ---- mean reversion ----------------------------------------------------------------------------------
def zscore_reversion(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 5)
    m, sd = roll(np.mean, b.c, 24), roll(np.std, b.c, 24)
    z = (b.c - m) / np.maximum(sd, 1e-9)
    er = b.efficiency(24)
    lg, sh = b.mat((z < -2.25) & (er < p["er_max"])), b.mat((z > 2.25) & (er < p["er_max"]))
    r, j = np.nonzero((lg | sh) & b.done & (b.end >= 29) & (b.end < N_RTH - 60))
    side = np.where(lg[r, j], 1, -1)
    return Signals(market(f, r, b.end[j], side, p["stop_atr"] * f.atr[r], target=tick(b.px(m)[r, j])))


def anchored_vwap(s: Sessions, f: Features, p: P) -> Signals:
    """Fade large gaps between price and VWAP anchored at the 17:00 CT session open."""
    b = bars(f, 5)
    av = session_vwap(f)[:, b.end]
    d = (b.C - av) / f.atr[:, None]
    lg, sh = d < -p["dev"], d > p["dev"]
    ps = np.c_[np.zeros(len(s), bool), (lg | sh)[:, :-1]]  # only the first bar of each excursion
    r, j = np.nonzero((lg | sh) & ~ps & b.done & (b.end >= 29) & (b.end < N_RTH - 60))
    side = np.where(lg[r, j], 1, -1)
    return Signals(market(f, r, b.end[j], side, p["stop_atr"] * f.atr[r], target=tick(av[r, j])))


def extreme_fade(s: Sessions, f: Features, p: P) -> Signals:
    """Very large day, first opposite 15-minute bar: play for a 40% retrace towards the prior close."""
    b = bars(f, 15)
    pc = f.prev_close[:, None]
    x = (b.C - pc) / f.atr[:, None]
    sh, lg = (x > p["ext"]) & (b.C < b.O), (x < -p["ext"]) & (b.C > b.O)
    r, j = np.nonzero((lg | sh) & b.done & (b.end >= 44) & (b.end < N_RTH - 60))
    side = np.where(lg[r, j], 1, -1)
    c = b.C[r, j]
    return Signals(market(f, r, b.end[j], side, p["stop_atr"] * f.atr[r], target=tick(c + 0.4 * (f.prev_close[r] - c))))


def _reclaim(f: Features, b: Bars, hi: np.ndarray, lo: np.ndarray, a: int, within: int, target: Any, target_r: float,
             z: int = 60) -> np.ndarray:
    """Close back inside a range after trading beyond it; stop past the furthest point of the excursion."""
    hi, lo = hi[:, None], lo[:, None]
    above, below = b.C > hi, b.C < lo
    lag1 = np.zeros(b.shape, bool), np.zeros(b.shape, bool)
    for x, y in zip(lag1, (above, below)):
        for n in range(1, within + 1):
            x[:, n:] |= y[:, :-n]
    inside = (b.C < hi) & (b.C > lo)
    prev_in = np.c_[np.zeros(len(inside), bool), inside[:, :-1]]
    sh, lg = inside & ~prev_in & lag1[0], inside & ~prev_in & lag1[1]
    r, j = np.nonzero((lg ^ sh) & b.done & (b.end >= a) & (b.end < N_RTH - z))
    side = np.where(lg[r, j], 1, -1)
    ph, pl = np.maximum.accumulate(b.H, 1)[r, j], np.minimum.accumulate(b.L, 1)[r, j]
    c = b.C[r, j]
    d = np.where(side > 0, c - pl, ph - c) + 0.02 * f.atr[r]
    tg = None
    if target is not None:
        t = np.where(side > 0, target[1][r], target[0][r])
        tg = np.where(side * (t - c) > 0, tick(t), nan)
    return market(f, r, b.end[j], side, d, target_r, target=tg)


def failed_orb(s: Sessions, f: Features, p: P) -> Signals:
    m = p["minutes"]
    hi, lo = _or(f, m)
    return Signals(_reclaim(f, bars(f, 5), hi, lo, m + 4, p["within"], (lo, hi), 0))


def volume_sweep(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 5)
    ph, pl = b.px(lag(roll(np.max, b.h, 24))), b.px(lag(roll(np.min, b.l, 24)))
    rng = np.maximum(b.H - b.L, TICK)
    loc = (b.C - b.L) / rng
    big = b.relvol() > p["volume"]
    lg = (b.L < pl) & (b.C > pl) & (loc > 0.6) & big
    sh = (b.H > ph) & (b.C < ph) & (loc < 0.4) & big
    r, j = np.nonzero((lg ^ sh) & b.done & (b.end >= 9) & (b.end < N_RTH - 60))
    side = np.where(lg[r, j], 1, -1)
    d = np.where(side > 0, b.C[r, j] - b.L[r, j], b.H[r, j] - b.C[r, j]) + 0.02 * f.atr[r]
    return Signals(market(f, r, b.end[j], side, d, p["target_r"]))


def ib_fade(s: Sessions, f: Features, p: P) -> Signals:
    """Unbroken first hour by 10:30 CT: rest limits at both edges, aiming for the middle."""
    hi, lo = _or(f, 60)
    q = 119
    ok = (hi - lo < p["ib_max"] * f.atr) & (f.cummax[:, q] <= hi) & (f.cummin[:, q] >= lo) & (hi - lo > 0.2 * f.atr)
    r = np.flatnonzero(ok)
    w, mid = p["stop_atr"] * f.atr[r], tick((hi[r] + lo[r]) / 2)
    kw: P = dict(kind=Kind.LIMIT, expiry=slot(13, 30), oco=r, target=mid)
    return Signals(np.concatenate([
        intents(r, RTH_OPEN + q, 1, up(lo[r]), dn(up(lo[r]) - w), **kw), intents(r, RTH_OPEN + q, -1, dn(hi[r]), up(dn(hi[r]) + w), **kw)]))


def shock_reversal(s: Sessions, f: Features, p: P) -> Signals:
    ret = lag((f.rth_c[:, -1] - f.prev_close) / f.atr)
    side = np.where(np.abs(ret) > p["shock"], -np.sign(ret), 0)
    if p["long_only"]:
        side = np.maximum(side, 0)
    return Signals(at_time(f, 4, side, 0.3))


def overnight_sweep(s: Sessions, f: Features, p: P) -> Signals:
    return Signals(_reclaim(f, bars(f, p["bar"]), f.on_high, f.on_low, p["bar"] * 2 - 1, 3, None, p["target_r"]))


# ---- volatility and breakouts ----------------------------------------------------------------------
def keltner_squeeze(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 15)
    m, sd, a = roll(np.mean, b.c, 20), roll(np.std, b.c, 20), roll(np.mean, b.tr(), 20)
    tight = 2 * sd < 1.5 * a
    run = np.zeros(len(tight), int)
    n = 0
    for i, t in enumerate(tight.tolist()):
        n = n + 1 if t else 0
        run[i] = n
    rel = ~tight & (np.r_[0, run[:-1]] >= p["bars"])
    return Signals(on_bars(f, b, rel & (b.c > m), rel & (b.c < m), p["stop_atr"], a=0, onset=False))


def _level_bracket(s: Sessions, f: Features, ph: np.ndarray, pl: np.ndarray, stop_atr: float, extra: np.ndarray | None = None,
                   target_r: float = 0.0) -> np.ndarray:
    q = 4  # after the first five minutes
    ok = (f.cummax[:, q] <= ph) & (f.cummin[:, q] >= pl)
    if extra is not None:
        ok &= extra
    r = np.flatnonzero(ok)
    w = stop_atr * f.atr[r]
    return _bracket(s, r, RTH_OPEN + q, ph[r], pl[r], ph[r] - w, pl[r] + w, target_r, slot(13, 30))


def _prior_extreme(f: Features, n: int) -> tuple[np.ndarray, np.ndarray]:
    h, l = f.day_high / f.roll_factor, f.day_low / f.roll_factor
    return lag(roll(np.nanmax, h, n)) * f.roll_factor, lag(roll(np.nanmin, l, n)) * f.roll_factor


def multiday_break(s: Sessions, f: Features, p: P) -> Signals:
    return Signals(_level_bracket(s, f, *_prior_extreme(f, p["days"]), p["stop_atr"]))


def compression_day(s: Sessions, f: Features, p: P) -> Signals:
    h, l = f.day_high / f.roll_factor, f.day_low / f.roll_factor
    if p["pattern"] == "inside":
        flag = (h < lag(h)) & (l > lag(l))
    else:
        rng = h - l
        flag = rng <= roll(np.nanmin, rng, 4)
    ok = np.r_[False, flag[:-1]]
    return Signals(_level_bracket(s, f, *_prior_extreme(f, 1), p["stop_atr"], ok))


def vol_shift(s: Sessions, f: Features, p: P) -> Signals:
    pc = f.prev_close
    tr = (np.fmax(f.day_high, pc) - np.fmin(f.day_low, pc)) / pc
    rising = lagged_mean(tr, 5) > p["ratio"] * lagged_mean(tr, 20)
    side = np.sign(f.rth_c[:, 29] - f.rth_open)
    return Signals(at_time(f, 29, np.where(rising, side, 0), p["stop_atr"]))


def close_anchor_break(s: Sessions, f: Features, p: P) -> Signals:
    d = p["trigger"] * f.atr
    return Signals(_level_bracket(s, f, f.prev_close + d, f.prev_close - d, p["stop_atr"]))


def vol_burst(s: Sessions, f: Features, p: P) -> Signals:
    """A 5-minute move several times larger than normal for that time of day."""
    b = bars(f, 5)
    m = np.abs(b.C - b.O) / f.prev_close[:, None]
    base = np.full(b.shape, nan)
    for j in range(b.shape[1]):
        base[:, j] = lagged_mean(m[:, j], 20)
    hit = (m > p["burst"] * base) & (b.end >= 9) & (b.end < N_RTH - 45) & b.done
    r, j = np.nonzero(hit)
    side = np.sign(b.C[r, j] - b.O[r, j])
    return Signals(market(f, r, b.end[j], side, 0.2 * f.atr[r], hold=p["hold"]))


def vol_cluster_orb(s: Sessions, f: Features, p: P) -> Signals:
    pc = f.prev_close
    tr = (np.fmax(f.day_high, pc) - np.fmin(f.day_low, pc)) / pc
    ok = lag(tr / f.atr_pct) > p["wide"]
    hi, lo = _or(f, 15)
    r = np.flatnonzero(ok)
    w = p["stop_atr"] * f.atr[r]
    return Signals(_bracket(s, r, RTH_OPEN + 14, hi[r], lo[r], hi[r] - w, lo[r] + w, 0.0, slot(13, 0)))


def wide_day(s: Sessions, f: Features, p: P) -> Signals:
    """Yesterday was wide and closed at its extreme: continuation or reversal today."""
    rng = f.day_high - f.day_low
    loc = (f.rth_c[:, -1] - f.day_low) / np.maximum(rng, TICK)
    sg = np.where(loc > 0.85, 1, np.where(loc < 0.15, -1, 0)) * (rng > p["wide"] * f.atr)
    side = np.nan_to_num(lag(sg.astype(float))) * (1 if p["mode"] == "follow" else -1)
    return Signals(at_time(f, 4, side, 0.3))


# ---- market structure and session behaviour ---------------------------------------------------------
def acceptance(s: Sessions, f: Features, p: P) -> Signals:
    b = bars(f, 30)
    ph, pl = s.prev[:, 1:2], s.prev[:, 2:3]
    ab, be = b.C > ph, b.C < pl
    two = lambda x: x & np.c_[np.zeros(len(s), bool), x[:, :-1]]  # noqa: E731
    lg, sh = two(ab), two(be)
    r = np.flatnonzero(((lg | sh) & b.done & (b.end < N_RTH - 60)).any(1))
    j = ((lg | sh) & b.done)[r].argmax(1)
    side = np.where(lg[r, j], 1, -1)
    return Signals(market(f, r, b.end[j], side, p["stop_atr"] * f.atr[r], p["target_r"]))


def ib_extension(s: Sessions, f: Features, p: P) -> Signals:
    """Break of a normal-or-narrow first hour, aiming for a set multiple of its height."""
    hi, lo = _or(f, 60)
    w = hi - lo
    r = np.flatnonzero(w < p["ib_max"] * f.atr)
    x = _bracket(s, r, RTH_OPEN + 59, hi[r], lo[r], (hi - w / 2)[r], (lo + w / 2)[r], 0.0, slot(13, 0))
    x["target"] = tick(x["price"] + x["side"] * p["extension"] * w[x["row"]])
    return Signals(x)


def open_outside_fail(s: Sessions, f: Features, p: P) -> Signals:
    ph, pl = s.prev[:, 1], s.prev[:, 2]
    outside = (f.rth_open > ph) | (f.rth_open < pl)
    b = bars(f, p["bar"])
    mid = (ph + pl) / 2
    tg = (mid, mid) if p["target"] == "middle" else (pl, ph)
    inside = (b.C < ph[:, None]) & (b.C > pl[:, None]) & b.done & (b.end < 150)
    r = np.flatnonzero(outside & inside.any(1))
    j = inside[r].argmax(1)
    side = np.where(f.rth_open[r] > ph[r], -1, 1)
    ext = np.where(side > 0, np.minimum.accumulate(b.L, 1)[r, j], np.maximum.accumulate(b.H, 1)[r, j])
    c = b.C[r, j]
    t = np.where(side > 0, tg[1][r], tg[0][r])
    d = side * (c - ext) + 0.02 * f.atr[r]
    return Signals(market(f, r, b.end[j], side, d, target=np.where(side * (t - c) > 0, tick(t), nan)))


def overnight_fade(s: Sessions, f: Features, p: P) -> Signals:
    """Fade the overnight move at the cash open for a fixed time. Inventory is a proxy: price change only."""
    c = pre_open(f)
    z = (c - f.prev_close) / f.atr
    side = np.where(np.abs(z) > p["min_move"], -np.sign(z), 0)
    r = np.flatnonzero(np.nan_to_num(side) != 0)
    st = directional(side[r], c[r] - side[r] * 0.2 * f.atr[r])
    return Signals(intents(r, RTH_OPEN - 1, side[r], c[r], st, exit_slot=RTH_OPEN + p["hold"]))


def swing_structure(s: Sessions, f: Features, p: P) -> Signals:
    """Confirmed swing points only: a swing exists once `wing` later bars have closed."""
    b, w = bars(f, 5), p["wing"]
    H, L, atr = b.H, b.L, f.atr
    rows: list[tuple[int, int, int, float, float]] = []
    win = np.lib.stride_tricks.sliding_window_view
    ph = H[:, w:-w] >= win(H, 2 * w + 1, axis=1).max(2)
    pl = L[:, w:-w] <= win(L, 2 * w + 1, axis=1).min(2)
    for r in range(len(s)):
        if not atr[r] > 0:
            continue
        hs, ls = np.flatnonzero(ph[r]) + w, np.flatnonzero(pl[r]) + w
        for j in range(12, 60):
            if not b.done[r, j]:
                break
            a, z = hs[hs + w <= j][-2:], ls[ls + w <= j][-2:]
            if len(a) < 2 or len(z) < 2 or max(a[-1], z[-1]) + w != j:
                continue
            h1, h2, l1, l2 = H[r, a[0]], H[r, a[1]], L[r, z[0]], L[r, z[1]]
            side = 1 if h2 > h1 and l2 > l1 else -1 if h2 < h1 and l2 < l1 else 0
            if side and 0.05 * atr[r] < h2 - l2 < 0.35 * atr[r] and l2 < b.C[r, j] < h2:
                rows.append((r, int(b.end[j]), side, h2 if side > 0 else l2, l2 if side > 0 else h2))
                break
    if not rows:
        return Signals(intents(np.zeros(0, int), 0, 1, 0.0, 0.0))
    ra, q, sd, e, st = (np.array(v) for v in zip(*rows))
    px = np.where(sd > 0, up(e) + TICK, dn(e) - TICK)
    st = directional(sd, st)
    tg = tick(px + sd * p["target_r"] * np.abs(px - st)) if p["target_r"] else nan
    return Signals(intents(ra, RTH_OPEN + q, sd, px, st, kind=Kind.STOP, expiry=slot(14, 0), target=tg))


def prior_vwap_touch(s: Sessions, f: Features, p: P) -> Signals:
    """Rest a limit at yesterday's volume-weighted price when today opens clearly away from it."""
    v = day_stat(f, f.vwap[:, -1])
    c = f.rth_c[:, 4]
    side = np.where(c - v > 0.15 * f.atr, 1, np.where(v - c > 0.15 * f.atr, -1, 0))
    r = np.flatnonzero(side != 0)
    px = tick(v[r])
    st = directional(side[r], px - side[r] * p["stop_atr"] * f.atr[r])
    return Signals(intents(r, RTH_OPEN + 4, side[r], px, st, kind=Kind.LIMIT, expiry=slot(13, 0),
                           target=tick(px + side[r] * p["target_r"] * np.abs(px - st))))


def double_level(s: Sessions, f: Features, p: P) -> Signals:
    """Two prior daily extremes within a small band form a level: trade its break or its rejection."""
    h1, h2, l1, l2 = (day_stat(f, x, n) for x, n in ((f.day_high, 1), (f.day_high, 2), (f.day_low, 1), (f.day_low, 2)))
    tol = p["tolerance"] * f.atr
    out = []
    for side, a, z in ((1, h1, h2), (-1, l1, l2)):
        lv = np.fmax(a, z) if side > 0 else np.fmin(a, z)
        c = f.rth_c[:, 4]
        r = np.flatnonzero((np.abs(a - z) < tol) & (side * (lv - c) > 0.05 * f.atr))
        w = 0.15 * f.atr[r]
        if p["mode"] == "break":
            px = np.where(side > 0, up(lv[r]) + TICK, dn(lv[r]) - TICK)
            out.append(intents(r, RTH_OPEN + 4, side, px, directional(side, px - side * w), kind=Kind.STOP, expiry=slot(13, 30), oco=r))
        else:
            px = tick(lv[r])
            st = directional(-side, px + side * w)
            out.append(intents(r, RTH_OPEN + 4, -side, px, st, kind=Kind.LIMIT, expiry=slot(13, 30), oco=r,
                               target=tick(px - side * 2 * w)))
    return Signals(np.concatenate(out))


# ---- statistical and adaptive ---------------------------------------------------------------------------
def _refits(n: int, first: int, every: int) -> list[tuple[int, int]]:
    return [(a, min(a + every, n)) for a in range(first, n, every)]


def hmm_high_vol(x: np.ndarray, first: int, every: int, window: int) -> np.ndarray:
    """P(high-volatility state) for the NEXT day from a two-state Gaussian HMM refitted on past data only."""
    n, out = len(x), np.full(len(x), nan)
    for a, z in _refits(n, first, every):
        y = x[max(0, a - window) : a]
        mu, sd = np.percentile(y, [25, 75]), np.full(2, y.std() + 1e-6)
        A, pi = np.array([[0.95, 0.05], [0.05, 0.95]]), np.full(2, 0.5)
        for _ in range(15):
            B = np.exp(-0.5 * ((y[:, None] - mu) / sd) ** 2) / sd + 1e-300
            al, be, c = np.empty_like(B), np.ones_like(B), np.empty(len(y))
            v = pi * B[0]
            for t in range(len(y)):
                if t:
                    v = (al[t - 1] @ A) * B[t]
                c[t] = v.sum()
                al[t] = v / c[t]
            for t in range(len(y) - 2, -1, -1):
                be[t] = A @ (B[t + 1] * be[t + 1]) / c[t + 1]
            g = al * be
            g /= g.sum(1, keepdims=True)
            xi = A * np.einsum("ti,tj->ij", al[:-1], B[1:] * be[1:] / c[1:, None])
            A = xi / xi.sum(1, keepdims=True)
            pi = g[0]
            mu = (g * y[:, None]).sum(0) / g.sum(0)
            sd = np.sqrt((g * (y[:, None] - mu) ** 2).sum(0) / g.sum(0)) + 1e-3
        hi, st = int(mu.argmax()), al[-1]
        for t in range(a, z):
            out[t] = (st @ A)[hi]  # forecast made before day t is seen
            st = (st @ A) * (np.exp(-0.5 * ((x[t] - mu) / sd) ** 2) / sd + 1e-300)
            st = st / st.sum()
    return out


def hmm_regime(s: Sessions, f: Features, p: P) -> Signals:
    x = fill(np.log(np.maximum((f.day_high - f.day_low) / f.prev_close, 1e-5)))
    hot = hmm_high_vol(x, p.get("first", 252), 63, 500) > p["prob"]
    side = np.sign(f.rth_c[:, 59] - f.rth_open)
    return Signals(at_time(f, 59, np.where(hot, side, 0), p["stop_atr"]))


def _five_minute_returns(f: Features) -> np.ndarray:
    b = bars(f, 5)
    return np.diff(np.log(b.C), axis=1)


def autocorr_adaptive(s: Sessions, f: Features, p: P) -> Signals:
    r = _five_minute_returns(f)
    num, den = lagged_mean((r[:, 1:] * r[:, :-1]).sum(1), p["days"]), lagged_mean((r**2).sum(1), p["days"])
    ac = num / den
    last = np.sign(f.rth_c[:, 59] - f.rth_c[:, 29])
    return Signals(at_time(f, 59, np.where(np.abs(ac) > p["min_ac"], np.sign(ac) * last, 0), 0.2))


def variance_ratio(s: Sessions, f: Features, p: P) -> Signals:
    """Trending if 30-minute variance exceeds six times 5-minute variance over recent days, reverting if below."""
    b = bars(f, 5)
    r = _five_minute_returns(f)
    lr = np.diff(np.log(b.C[:, 5::6]), axis=1)
    vr = lagged_mean((lr**2).mean(1), p["days"]) / (6 * lagged_mean((r**2).mean(1), p["days"]))
    mode = np.where(vr > 1 + p["band"], 1, np.where(vr < 1 - p["band"], -1, 0))[:, None]
    ph, pl = b.px(lag(roll(np.max, b.h, 24))), b.px(lag(roll(np.min, b.l, 24)))
    x = np.where(b.C > ph, 1, np.where(b.C < pl, -1, 0)) * mode
    return Signals(on_bars(f, b, x > 0, x < 0, 0.2, 2.0, a=29))


def return_tail(s: Sessions, f: Features, p: P) -> Signals:
    """Half-hour return in the tail of its own time-of-day distribution over the previous 120 sessions."""
    b = bars(f, 30)
    start = np.c_[f.rth_open, b.C[:, :-1]]
    ret = b.C / start - 1
    n = 120
    out = np.zeros(b.shape)
    if len(s) > n:
        w = np.lib.stride_tricks.sliding_window_view(ret, n, axis=0)[:-1]
        lo, hi = np.nanquantile(w, [p["tail"], 1 - p["tail"]], axis=2)
        out[n:] = np.where(ret[n:] > hi, 1, np.where(ret[n:] < lo, -1, 0))
    out *= 1 if p["mode"] == "follow" else -1
    r, j = np.nonzero((out != 0) & b.done & (b.end < N_RTH - 60))
    return Signals(market(f, r, b.end[j], out[r, j], 0.25 * f.atr[r], hold=60))


def _ridge(X: np.ndarray, y: np.ndarray, lam: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    m, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.c_[np.ones(len(X)), np.clip((X - m) / sd, -4, 4)]
    R = lam * np.eye(Z.shape[1])
    R[0, 0] = 0
    return np.linalg.solve(Z.T @ Z + R, Z.T @ y), m, sd


def _day_features(f: Features, q: int) -> np.ndarray:
    a, c, pc = f.atr, f.rth_c[:, q], f.prev_close
    day = (f.rth_c[:, -1] - f.rth_open) / a
    rng = np.maximum(f.cummax[:, q] - f.cummin[:, q], TICK)
    b = bars(f, 30)
    rv = b.relvol()[:, max(0, (q + 1) // 30 - 1)]
    return np.c_[(f.rth_open - pc) / a, (c - f.rth_open) / a, (c - f.vwap[:, q]) / a, (c - f.cummin[:, q]) / rng, rng / a,
                 np.log(np.maximum(rv, 0.05)), lag(day), lag(day, 2), (pc - f.daily_ma(20)) / a, (pc - f.daily_ma(50)) / a,
                 f.atr_pct * 100]


def ridge_day(s: Sessions, f: Features, p: P) -> Signals:
    """Ridge forecast of the move from 10:00 CT to the close, refitted quarterly on past sessions only."""
    q = 89
    X, y = _day_features(f, q), (f.rth_c[:, EXIT - RTH_OPEN] - f.rth_c[:, q]) / f.atr
    side = np.zeros(len(s))
    good = np.isfinite(X).all(1)
    for a, z in _refits(len(s), p.get("first", 500), 63):
        tr = np.flatnonzero(good[:a] & np.isfinite(y[:a]))
        if len(tr) < 60:
            continue
        w, m, sd = _ridge(X[tr], np.clip(y[tr], -2, 2), p["penalty"])
        hat = lambda V, w=w, m=m, sd=sd: np.c_[np.ones(len(V)), np.clip((V - m) / sd, -4, 4)] @ w  # noqa: E731
        cut = np.quantile(np.abs(hat(X[tr])), p["quantile"])
        te = np.flatnonzero(good[a:z]) + a
        h = hat(X[te])
        side[te] = np.where(np.abs(h) > cut, np.sign(h), 0)
    return Signals(at_time(f, q, side, 0.25))


def ridge_hour(s: Sessions, f: Features, p: P) -> Signals:
    """Pooled ridge forecast of the next hour, made at five times of day."""
    qs = [59, 119, 179, 239, 299]
    X = np.stack([np.c_[_day_features(f, q), np.full(len(s), q / 390)] for q in qs], 1)
    y = np.stack([(f.rth_c[:, min(q + 60, 389)] - f.rth_c[:, q]) / f.atr for q in qs], 1)
    good = np.isfinite(X).all(2) & np.isfinite(y)
    now_ok = np.isfinite(X).all(2)
    side = np.zeros(y.shape)
    for a, z in _refits(len(s), p.get("first", 500), 63):
        g = good[:a]
        if g.sum() < 200:
            continue
        w, m, sd = _ridge(X[:a][g], np.clip(y[:a][g], -1.5, 1.5), p["penalty"])
        hat = lambda V, w=w, m=m, sd=sd: np.c_[np.ones(len(V)), np.clip((V - m) / sd, -4, 4)] @ w  # noqa: E731
        cut = np.quantile(np.abs(hat(X[:a][g])), p["quantile"])
        i, k = np.nonzero(now_ok[a:z])
        h = hat(X[i + a, k])
        side[i + a, k] = np.where(np.abs(h) > cut, np.sign(h), 0)
    r, k = np.nonzero(side)
    return Signals(market(f, r, np.array(qs)[k], side[r, k], 0.2 * f.atr[r], hold=60))


def tod_expectancy(s: Sessions, f: Features, p: P) -> Signals:
    """Trade a half-hour only while its own trailing average return is statistically different from zero."""
    b = bars(f, 30)
    start = np.c_[f.rth_open, b.C[:, :-1]]
    ret = (b.C - start) / f.atr[:, None]
    n = p["days"]
    r_, j_, sd_ = [], [], []
    for j in range(1, b.shape[1] - 1):
        m = lagged_mean(ret[:, j], n)
        v = lagged_mean(ret[:, j] ** 2, n) - m**2
        t = m / np.sqrt(np.maximum(v, 1e-12) / n)
        r = np.flatnonzero(np.abs(t) > p["t_min"])
        r_.append(r)
        j_.append(np.full(len(r), b.end[j - 1]))
        sd_.append(np.sign(t[r]))
    r, q, side = np.concatenate(r_), np.concatenate(j_), np.concatenate(sd_)
    return Signals(market(f, r, q, side, 0.2 * f.atr[r], hold=30))


def adaptive_switch(s: Sessions, f: Features, p: P) -> Signals:
    """Follow the first hour if following has paid lately, fade it if fading has."""
    sg = np.sign(f.rth_c[:, 59] - f.rth_open)
    pay = sg * (f.rth_c[:, EXIT - RTH_OPEN] - f.rth_c[:, 59]) / f.atr
    return Signals(at_time(f, 59, sg * np.sign(lagged_mean(pay, p["days"])), p["stop_atr"]))


# ---- hypotheses suggested by scripts/explore_train.py (2013-2018 only) ----------------------------------------
def morning_persistence(s: Sessions, f: Features, p: P) -> Signals:
    r_, q_, sd_ = [], [], []
    for q in (29, 59, 89):
        prev = f.rth_open if q == 29 else f.rth_c[:, q - 30]
        d = (f.rth_c[:, q] - prev) / f.atr
        r = np.flatnonzero(np.abs(d) > p["min_move"])
        r_.append(r)
        q_.append(np.full(len(r), q))
        sd_.append(np.sign(d[r]))
    r, side = np.concatenate(r_), np.concatenate(sd_)
    return Signals(market(f, r, np.concatenate(q_), side, p["stop_atr"] * f.atr[r], hold=30))


def quiet_open(s: Sessions, f: Features, p: P) -> Signals:
    d = (f.rth_c[:, 89] - f.rth_open) / f.atr
    return Signals(at_time(f, 89, np.where(np.abs(d) < p["max_move"], np.sign(d), 0), p["stop_atr"]))


def premarket_drift(s: Sessions, f: Features, p: P) -> Signals:
    q = slot(5, 59)
    c = s.c[:, q]
    ok = np.isfinite(c)
    if p["after_down_day"]:
        ok &= lag(f.rth_c[:, -1] - f.rth_open) < 0
    r = np.flatnonzero(ok)
    return Signals(intents(r, q, 1, c[r], dn(c[r] - 0.15 * f.atr[r]), exit_slot=slot(6, 30) if p["exit"] == "6:30" else slot(7, 0)))


def post_close_drift(s: Sessions, f: Features, p: P) -> Signals:
    q = RTH_CLOSE - 1
    c = s.c[:, q]
    side = np.ones(len(s)) if p["mode"] == "long" else np.sign(c - f.rth_open)
    r = np.flatnonzero(np.isfinite(c) & (np.nan_to_num(side) != 0))
    st = directional(side[r], c[r] - side[r] * p["stop_atr"] * f.atr[r])
    return Signals(intents(r, q, side[r], c[r], st, exit_slot=slot(15, 29)))


T, M, V, S, A = "trend and momentum", "mean reversion", "volatility and breakout", "market structure", "statistical and adaptive"
E1 = "Time exit 14:59 CT."
OWN = "Original"


def _s(name: str, title: str, fam: str, fn: Any, grid: P, why: str, entry: str, exits: str, regime: str, *, source: str = OWN,
       mx: int = 1, proxy: str = "", history: int = 160) -> Strategy:
    return Strategy(name, title, "original" if source.startswith(OWN) else "adapted", fn, grid, source, why, "", mx, fam, entry, exits,
                    regime, proxy, history)


LIBRARY2: list[Strategy] = [
    _s("mtf_align", "Multi-timeframe alignment", T, mtf_align, dict(stop_atr=[0.15, 0.3], target_r=[0.0, 3.0]),
       "Moves backed by several horizons at once are less likely to be noise.",
       "5-minute close crosses to the side of its 20-bar average while 15 and 30-minute averages slope the same way.",
       f"ATR stop; none or 3R target. {E1}", "Orderly trends"),
    _s("kama_trend", "Adaptive moving-average trend", T, kama_trend, dict(er_min=[0.3, 0.5], stop_atr=[0.2, 0.35]),
       "An average that speeds up in clean moves avoids whipsaw.", "15-minute close on one side of KAMA(10,2,30) with efficiency above a floor.",
       f"ATR stop. {E1}", "Efficient trends", source="Kaufman, Trading Systems and Methods"),
    _s("vol_momentum", "Volatility-scaled momentum", T, vol_momentum, dict(bars=[8, 26], stop_atr=[0.2, 0.35]),
       "Returns that are large for current volatility show under-reaction.", "8 or 26-bar return on 15-minute bars passes 1.5 standard deviations.",
       f"ATR stop. {E1}", "Trending", source="Adapted from Moskowitz, Ooi & Pedersen, Time Series Momentum, JFE 2012"),
    _s("trend_accel", "Trend acceleration", T, trend_accel, dict(stop_atr=[0.15, 0.3], target_r=[0.0, 3.0]),
       "A trend that steepens is drawing in new participants.", "12-bar regression slope passes 1.5 times the 36-bar slope, same sign (5-minute bars).",
       f"ATR stop; none or 3R target. {E1}", "Building trends"),
    _s("orb_retest", "Breakout then retest", T, orb_retest, dict(stop_atr=[0.12, 0.2], target_r=[2.0, 3.0]),
       "A retest gives a better price and a closer stop than chasing the break.", "After a 5-minute close beyond the 30-minute range, limit order at the broken edge until 12:30 CT.",
       f"ATR stop inside the range; 2R or 3R. {E1}", "Breakouts that pause"),
    _s("consolidation", "Trend resumes after consolidation", T, consolidation, dict(tight=[0.15, 0.25], target_r=[0.0, 3.0]),
       "A tight pause after a move means the move was not rejected.", "Move over 0.4 ATR, then a one-hour range under 0.15 or 0.25 ATR: stop order beyond it, with the trend.",
       f"Stop at the other side of the pause. {E1}", "Trend days"),
    _s("exhaustion", "Momentum exhaustion", T, exhaustion, dict(rsi=[75, 85], target_r=[1.5, 3.0]),
       "Late buyers are trapped when a stretched move prints its first opposite bar.", "RSI(7) beyond 75 or 85 on the prior 15-minute bar, over 0.5 ATR from the open, then an opposite close.",
       f"Stop past the two-bar extreme; 1.5R or 3R. {E1}", "Climactic days"),
    _s("adx_trend", "Directional movement trend", T, adx_trend, dict(adx=[20, 30], stop_atr=[0.2, 0.35]),
       "Trade direction only when trend strength is confirmed.", "ADX(14) above 20 or 30 with +DI or -DI leading, on 15-minute bars.", f"ATR stop. {E1}",
       "Strong trends", source="Wilder (1978)"),
    _s("regression_pullback", "Regression-line pullback", T, regression_pullback, dict(bars=[24, 48], dip=[1.5, 2.0]),
       "Residuals around a strong trend line revert to the line.", "Close 1.5 or 2 residual deviations against a slope worth over 0.3 ATR.", f"0.2 ATR stop, 2R. {E1}", "Steady trends", mx=2),
    _s("stoch_pullback", "Stochastic pullback with daily trend", T, stoch_pullback, dict(stop_atr=[0.2, 0.3], target_r=[2.0, 3.0]),
       "Dips in a daily uptrend are liquidity events, not reversals.", "15-minute stochastic(14) leaves the 20 or 80 zone in the direction of the 50-day average.",
       f"ATR stop, 2R or 3R. {E1}", "Daily trends", mx=2),
    _s("trend_vote", "Trend committee", T, trend_vote, dict(votes=[4, 5], time=["9:30", "10:30"]),
       "Averaging weak signals cuts noise without choosing a winner.", "At a fixed time, open, VWAP, prior close, 26-bar average and 20-day average vote; 4 or 5 net votes needed.",
       f"0.25 ATR stop. {E1}", "Trend days"),
    _s("zscore_reversion", "Rolling z-score reversion", M, zscore_reversion, dict(er_max=[0.2, 0.35], stop_atr=[0.12, 0.2]),
       "In inefficient, choppy tape, stretched prices are paid liquidity provision.", "5-minute close beyond 2.25 deviations of its 2-hour mean with low efficiency.",
       f"Target the mean; ATR stop. {E1}", "Chop", mx=2),
    _s("anchored_vwap", "Anchored VWAP reversion", M, anchored_vwap, dict(dev=[0.5, 0.8], stop_atr=[0.15, 0.3]),
       "The full-session average price is a fair-value anchor.", "Price 0.5 or 0.8 ATR from VWAP anchored at 17:00 CT.", f"Target that VWAP; ATR stop. {E1}", "Range days"),
    _s("extreme_fade", "ATR-extreme retrace", M, extreme_fade, dict(ext=[1.0, 1.4], stop_atr=[0.15, 0.3]),
       "Daily range is bounded in practice; very stretched days give some back.", "Over 1.0 or 1.4 ATR from the prior close, first opposite 15-minute bar.",
       f"Target 40% retrace; ATR stop. {E1}", "Very large days"),
    _s("failed_orb", "Failed opening breakout", M, failed_orb, dict(minutes=[15, 30], within=[6, 12]),
       "A break that cannot hold leaves trapped traders on the wrong side.", "5-minute close back inside the opening range within 30 or 60 minutes of closing outside it.",
       f"Stop past the day's extreme; target the other side. {E1}", "Range days"),
    _s("volume_sweep", "High-volume sweep reversal", M, volume_sweep, dict(volume=[1.5, 2.5], target_r=[1.5, 3.0]),
       "Heavy volume with no follow-through suggests absorption.", "5-minute bar takes the 2-hour extreme on 1.5 or 2.5 times usual volume and closes back inside.",
       f"Stop past the bar. {E1}", "Two-way markets", mx=2, proxy="Absorption and stop runs are inferred from price and volume. Bars do not show orders or liquidity."),
    _s("ib_fade", "First-hour range fade", M, ib_fade, dict(ib_max=[0.5, 0.8], stop_atr=[0.1, 0.2]),
       "If the first hour still holds at 10:30 the day is likely balanced.", "Limits at both edges of an unbroken first hour, 10:30 to 13:30 CT.", f"Target the middle; ATR stop. {E1}", "Balanced days"),
    _s("shock_reversal", "Reversal after a shock day", M, shock_reversal, dict(shock=[0.8, 1.2], long_only=[False, True]),
       "Forced selling and buying overshoots.", "Prior close-to-close move over 0.8 or 1.2 ATR: enter against it at 8:35 CT.", f"0.3 ATR stop. {E1}", "After shocks"),
    _s("overnight_sweep", "Overnight extreme rejection", M, overnight_sweep, dict(bar=[5, 15], target_r=[1.5, 3.0]),
       "Failed breaks of the overnight range trap early traders.", "Close back inside the overnight range within 3 bars of closing outside it.", f"Stop past the day's extreme. {E1}",
       "Balanced days", proxy="Trapped traders are assumed, not observed."),
    _s("keltner_squeeze", "Bollinger-Keltner squeeze release", V, keltner_squeeze, dict(bars=[3, 6], stop_atr=[0.2, 0.35]),
       "Compression ends in expansion.", "Bollinger(20,2) leaves Keltner(20,1.5) after 3 or 6 bars inside, on 15-minute bars.", f"ATR stop. {E1}", "After quiet periods", source="Carter, Mastering the Trade"),
    _s("multiday_break", "Multi-day range breakout", V, multiday_break, dict(days=[3, 10], stop_atr=[0.15, 0.25]),
       "Wider ranges hold more resting orders.", "Stop orders beyond the prior 3 or 10-day cash extremes.", f"ATR stop. {E1}", "Range expansion"),
    _s("compression_day", "Inside-day and NR4 breakout", V, compression_day, dict(pattern=["inside", "nr4"], stop_atr=[0.15, 0.25]),
       "A narrow day is stored energy.", "After an inside day or the narrowest of 4, stop orders beyond that day's range.", f"ATR stop. {E1}", "After quiet days", source="Crabel (1990)"),
    _s("vol_shift", "Volatility regime shift", V, vol_shift, dict(ratio=[1.15, 1.35], stop_atr=[0.2, 0.35]),
       "Trends carry further just as volatility picks up.", "5-day range over 1.15 or 1.35 times the 20-day: follow the first half hour.", f"ATR stop. {E1}", "Rising volatility"),
    _s("close_anchor_break", "ATR break from prior close", V, close_anchor_break, dict(trigger=[0.5, 0.8], stop_atr=[0.15, 0.25]),
       "Distance from the last settlement drives hedging flows.", "Stop orders 0.5 or 0.8 ATR from the prior cash close.", f"ATR stop. {E1}", "Large days"),
    _s("vol_burst", "Time-of-day volatility burst", V, vol_burst, dict(burst=[3.0, 4.5], hold=[30, 120]),
       "News is absorbed over minutes, not instantly.", "5-minute body 3 or 4.5 times normal for that time of day.", "0.2 ATR stop; exit after 30 or 120 minutes.", "News", mx=2,
       proxy="News is inferred from the size of the move."),
    _s("vol_cluster_orb", "Opening breakout after a wide day", V, vol_cluster_orb, dict(wide=[1.2, 1.6], stop_atr=[0.15, 0.25]),
       "Volatility clusters, so breakouts after wide days have room.", "Prior day's range over 1.2 or 1.6 ATR: 15-minute range breakout.", f"ATR stop. {E1}", "High volatility"),
    _s("wide_day", "Follow or fade a wide directional day", V, wide_day, dict(mode=["follow", "fade"], wide=[0.9, 1.2]),
       "Unfinished flow may continue, or an overshoot may correct.", "Prior day wide and closed in its outer 15%: enter at 8:35 CT.", f"0.3 ATR stop. {E1}", "After trend days"),
    _s("acceptance", "Acceptance beyond prior range", S, acceptance, dict(stop_atr=[0.15, 0.3], target_r=[0.0, 3.0]),
       "Time spent beyond a level is stronger evidence than a touch.", "Two 30-minute closes in a row beyond the prior day's high or low.", f"ATR stop. {E1}", "Migration of value"),
    _s("ib_extension", "Initial balance extension", S, ib_extension, dict(ib_max=[0.5, 0.9], extension=[1.0, 2.0]),
       "Narrow first hours tend to be extended.", "Break of the first hour if it is under 0.5 or 0.9 ATR.", f"Stop at mid-range; target 1 or 2 range heights. {E1}", "Trend days", source="Adapted from Steidlmayer's Market Profile"),
    _s("open_outside_fail", "Open outside, fail back in", S, open_outside_fail, dict(bar=[5, 15], target=["middle", "far"]),
       "A rejected open outside yesterday's range often rotates through it.", "Opens beyond the prior range and closes back inside by 11:00 CT.", f"Stop past the extreme; target middle or far side. {E1}", "Failed gaps", source="Adapted from the Market Profile 80% rule"),
    _s("overnight_fade", "Overnight inventory fade", S, overnight_fade, dict(min_move=[0.1, 0.3], hold=[30, 90]),
       "Overnight positions are unwound at the cash open.", "Fade the overnight move at 8:30 CT.", "0.2 ATR stop; exit after 30 or 90 minutes.", "One-sided nights",
       source="Original, from exploration of 2013-2018", proxy="Inventory is inferred from the overnight price change."),
    _s("swing_structure", "Swing structure break", S, swing_structure, dict(wing=[2, 4], target_r=[0.0, 2.0]),
       "Higher highs and higher lows define a trend.", "Two rising (falling) confirmed swing highs and lows: stop order beyond the last swing.", f"Stop at the last opposite swing. {E1}", "Intraday trends"),
    _s("prior_vwap_touch", "Prior-day VWAP retest", S, prior_vwap_touch, dict(stop_atr=[0.12, 0.2], target_r=[2.0, 3.0]),
       "Yesterday's average price is where acceptance is tested.", "Opens over 0.15 ATR away: limit at the prior day's VWAP until 13:00 CT.", f"ATR stop, 2R or 3R. {E1}", "Orderly pullbacks"),
    _s("double_level", "Double top or bottom level", S, double_level, dict(mode=["break", "fade"], tolerance=[0.08, 0.15]),
       "Levels seen twice attract orders.", "Two prior daily highs or lows within 0.08 or 0.15 ATR: trade the break or the rejection.", f"0.15 ATR stop; 2R on fades. {E1}", "Well-defined ranges",
       proxy="Resting orders are assumed, not observed."),
    _s("hmm_regime", "Hidden Markov volatility regime", A, hmm_regime, dict(prob=[0.5, 0.8], stop_atr=[0.2, 0.35]),
       "First-hour moves persist in the high-volatility state.", "Two-state HMM on daily range, refitted quarterly: if the high state is likely, follow the first hour.", f"ATR stop. {E1}",
       "High-volatility state", source="Method: Hamilton (1989)", history=800),
    _s("autocorr_adaptive", "Rolling autocorrelation", A, autocorr_adaptive, dict(days=[5, 20], min_ac=[0.0, 0.03]),
       "Short-term serial correlation is persistent across days.", "Follow or fade the 9:00-9:30 CT move by the sign of recent 5-minute autocorrelation.", f"0.2 ATR stop. {E1}", "Adapts"),
    _s("variance_ratio", "Variance-ratio regime", A, variance_ratio, dict(days=[5, 20], band=[0.05, 0.15]),
       "The variance ratio separates trending from reverting tape.", "2-hour breakout: follow if the recent ratio is above 1, fade if below.", f"0.2 ATR stop, 2R. {E1}", "Adapts", source="Method: Lo & MacKinlay (1988)"),
    _s("return_tail", "Tail returns by time of day", A, return_tail, dict(mode=["follow", "fade"], tail=[0.02, 0.05]),
       "Abnormal half-hours either continue or correct.", "Half-hour return in its own 2% or 5% tail over 120 sessions.", "0.25 ATR stop; exit after 60 minutes.", "Unusual moves", mx=2),
    _s("ridge_day", "Ridge forecast of the day", A, ridge_day, dict(penalty=[30.0, 300.0], quantile=[0.5, 0.8]),
       "Many weak predictors combined with shrinkage may beat any one rule.", "At 10:00 CT, 11 features forecast the move to the close; trade the strongest half or fifth.", f"0.25 ATR stop. {E1}", "All", history=3600),
    _s("ridge_hour", "Ridge forecast of the next hour", A, ridge_hour, dict(penalty=[100.0], quantile=[0.7, 0.85, 0.95]),
       "Pooling times of day gives more samples.", "Five times a day, 12 features forecast the next hour.", "0.2 ATR stop; exit after 60 minutes.", "All", mx=3, history=3600),
    _s("tod_expectancy", "Rolling time-of-day drift", A, tod_expectancy, dict(days=[120, 250], t_min=[1.5, 2.25]),
       "Recurring flows leave a pattern at fixed times.", "Trade a half hour while its trailing mean return has |t| over 1.5 or 2.25.", "0.2 ATR stop; exit after 30 minutes.", "Stable seasonality", mx=3, history=300),
    _s("adaptive_switch", "Follow-or-fade switch", A, adaptive_switch, dict(days=[20, 60], stop_atr=[0.2, 0.35]),
       "Trend and reversion regimes last for weeks.", "Follow or fade the first hour, whichever paid over the last 20 or 60 sessions.", f"ATR stop. {E1}", "Adapts"),
    _s("morning_persistence", "Morning half-hour persistence", A, morning_persistence, dict(min_move=[0.05, 0.15], stop_atr=[0.15, 0.25]),
       "Half-hour moves before 10:30 CT carried into the next half hour in 2013-2018.", "At 9:00, 9:30 and 10:00 CT, follow the last half hour.", "ATR stop; exit after 30 minutes.", "Mornings",
       source="Original, from exploration of 2013-2018", mx=3),
    _s("quiet_open", "Quiet-open continuation", A, quiet_open, dict(max_move=[0.1, 0.2], stop_atr=[0.2, 0.3]),
       "Small early moves were more reliable than large ones in 2013-2018.", "At 10:00 CT, follow the direction if the move is under 0.1 or 0.2 ATR.", f"ATR stop. {E1}", "Quiet opens", source="Original, from exploration of 2013-2018"),
    _s("premarket_drift", "Pre-market drift", A, premarket_drift, dict(after_down_day=[False, True], exit=["6:30", "7:00"]),
       "US participants arriving around 7:00 ET push prices up on average.", "Buy at 6:00 CT.", "0.15 ATR stop; exit 6:30 or 7:00 CT.", "Quiet mornings", source="Original, from exploration of 2013-2018"),
    _s("post_close_drift", "After-close drift", A, post_close_drift, dict(mode=["long", "with_day"], stop_atr=[0.1, 0.2]),
       "Hedges are lifted after the cash close.", "At 15:00 CT, buy, or follow the day's direction.", "ATR stop; exit 15:29 CT.", "All", source="Original, from exploration of 2013-2018",
       proxy="Hedging flow is assumed, not observed."),
]
