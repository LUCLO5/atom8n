"""Strategy library: published adaptations, standard practitioner rules and original variants.

Grids are deliberately small. Every configuration here counts as a trial in the
multiple-testing correction, whether or not it looks good.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..calendar import MINUTES, RTH_CLOSE, RTH_OPEN, slot
from ..data import Sessions
from ..features import N_RTH, Features
from ..fills import TICK, Kind
from .base import EXIT, Signals, Strategy, bar_slot, directional, dn, intents, up

P = dict[str, Any]


def _bracket(s: Sessions, rows: np.ndarray, sl: int, hi: np.ndarray, lo: np.ndarray, stop_l: np.ndarray,
             stop_s: np.ndarray, tgt_r: float, expiry: int, exit_slot: int = EXIT) -> np.ndarray:
    """Resting buy stop above and sell stop below; the first to fill cancels the other."""
    bp, sp = up(hi) + TICK, dn(lo) - TICK
    sl_l, sl_s = dn(stop_l), up(stop_s)
    tl = up(bp + tgt_r * (bp - sl_l)) if tgt_r else np.nan
    ts = dn(sp - tgt_r * (sl_s - sp)) if tgt_r else np.nan
    kw: P = dict(kind=Kind.STOP, expiry=expiry, exit_slot=exit_slot, oco=rows)
    return np.concatenate([
        intents(rows, sl, 1, bp, sl_l, target=tl, **kw),
        intents(rows, sl, -1, sp, sl_s, target=ts, **kw),
    ])


def _or(f: Features, m: int) -> tuple[np.ndarray, np.ndarray]:
    return f.cummax[:, m - 1], f.cummin[:, m - 1]


def orb(s: Sessions, f: Features, p: P) -> Signals:
    hi, lo = _or(f, p["minutes"])
    r = np.arange(len(s))
    mid = (hi + lo) / 2
    far = p["stop"] == "opposite"
    x = _bracket(s, r, RTH_OPEN + p["minutes"] - 1, hi, lo, lo if far else mid, hi if far else mid,
                 p["target_r"], slot(13, 0))
    return Signals(x)


def orb_candle(s: Sessions, f: Features, p: P) -> Signals:
    """Zarattini & Aziz (2023): trade the direction of the first candle at the next open."""
    m = p["minutes"]
    c = f.rth_c[:, m - 1]
    side = np.sign(c - f.rth_open)
    hi, lo = _or(f, m)
    stop = np.where(side > 0, dn(lo), up(hi))
    r = np.flatnonzero(side != 0)
    tgt = c + side * p["target_r"] * np.abs(c - stop)
    return Signals(intents(r, RTH_OPEN + m - 1, side[r], c[r], stop[r], target=np.round(tgt[r] * 4) / 4))


def orb_vol(s: Sessions, f: Features, p: P) -> Signals:
    """Opening range breakout only when the opening range is small or large relative to normal."""
    m = p["minutes"]
    hi, lo = _or(f, m)
    rel = (hi - lo) / f.atr
    ok = rel < p["cut"] if p["regime"] == "narrow" else rel >= p["cut"]
    r = np.flatnonzero(ok)
    return Signals(_bracket(s, r, RTH_OPEN + m - 1, hi[r], lo[r], lo[r], hi[r], 0.0, slot(13, 0)))


def noise_area(s: Sessions, f: Features, p: P) -> Signals:
    """Zarattini, Aziz & Barbon (2024): leave the 'noise area', trail with band/VWAP, check half-hourly."""
    d = len(s)
    c, o = f.rth_c, f.rth_open[:, None]
    move = np.abs(c / o - 1)
    n = p["lookback"]
    sigma = np.full_like(move, np.nan)
    if d > n:
        cs = np.cumsum(np.nan_to_num(move), 0)
        sigma[n:] = (cs[n - 1 : -1] - np.r_[np.zeros((1, N_RTH)), cs[: d - n - 1]]) / n
    pc = f.prev_close[:, None]
    ub = np.fmax(o, pc) * (1 + p["band"] * sigma)
    lb = np.fmin(o, pc) * (1 - p["band"] * sigma)
    vw = f.vwap
    checks = np.arange(29, N_RTH - 31, 30)
    long_, short = c[:, checks] > ub[:, checks], c[:, checks] < lb[:, checks]
    r, j = np.nonzero(long_ | short)
    side = np.where(long_[r, j], 1, -1)
    q = checks[j]
    px = c[r, q]
    trail_ref = np.where(side > 0, np.fmax(ub[r, q], vw[r, q]), np.fmin(lb[r, q], vw[r, q]))
    hard = px - side * p["hard_atr"] * f.atr[r]  # catastrophe stop; the paper has none intrabar
    el = np.zeros((d, MINUTES), bool)
    es = np.zeros((d, MINUTES), bool)
    el[:, RTH_OPEN + checks] = c[:, checks] < np.fmax(ub, vw)[:, checks]
    es[:, RTH_OPEN + checks] = c[:, checks] > np.fmin(lb, vw)[:, checks]
    ok = side * (px - trail_ref) > 0
    x = intents(r, RTH_OPEN + q, side, px, directional(side, hard))[ok]
    return Signals(x, el, es)


def _vwap_z(f: Features) -> np.ndarray:
    with np.errstate(all="ignore"):
        return (f.rth_c - f.vwap) / f.vwap_sd


def vwap_reversion(s: Sessions, f: Features, p: P) -> Signals:
    k = 5
    e = np.arange(k - 1, N_RTH, k)
    z = _vwap_z(f)[:, e]
    use = (e >= 60) & (e < N_RTH - 60)
    prev = np.c_[np.full(len(s), np.nan), z[:, :-1]]
    hit = (np.abs(z) >= p["z"]) & (np.abs(prev) < p["z"]) & use
    r, j = np.nonzero(hit)
    side = -np.sign(z[r, j])
    q = e[j]
    px, sd = f.rth_c[r, q], f.vwap_sd[r, q]
    return Signals(intents(r, RTH_OPEN + q, side, px, directional(side, px - side * p["stop_sd"] * sd),
                           target=np.round(f.vwap[r, q] * 4) / 4))


def vwap_trend(s: Sessions, f: Features, p: P) -> Signals:
    """Hold the side of VWAP; leave when a bar closes back through it."""
    k = p["bar"]
    e = np.arange(k - 1, N_RTH, k)
    c, vw = f.rth_c[:, e], f.vwap[:, e]
    above = c > vw
    prev = np.c_[~above[:, :1], above[:, :-1]]
    use = (e >= 29) & (e < N_RTH - 45)
    r, j = np.nonzero((above != prev) & use & (np.abs(c - vw) > p["min_atr"] * f.atr[:, None]))
    side = np.where(above[r, j], 1, -1)
    px = c[r, j]
    el = np.zeros((len(s), MINUTES), bool)
    es = np.zeros((len(s), MINUTES), bool)
    el[:, RTH_OPEN + e], es[:, RTH_OPEN + e] = ~above, above
    return Signals(intents(r, RTH_OPEN + e[j], side, px, directional(side, px - side * 0.35 * f.atr[r])), el, es)


def ma_trend(s: Sessions, f: Features, p: P) -> Signals:
    k = 15
    fast, slow = f.ema(k, p["fast"]), f.ema(k, p["slow"])
    up_ = fast > slow
    fl = up_.ravel()
    cross = np.r_[False, fl[1:] != fl[:-1]].reshape(up_.shape) & f.complete(k)
    j_all = np.arange(up_.shape[1])
    r, j = np.nonzero(cross & (j_all < up_.shape[1] - 3))
    side = np.where(up_[r, j], 1, -1)
    px = f.bars(k)[3][r, j]
    return Signals(intents(r, bar_slot(j, k), side, px, directional(side, px - side * p["stop_atr"] * f.atr[r]),
                           trail=p["stop_atr"] * f.atr[r]))


def donchian(s: Sessions, f: Features, p: P) -> Signals:
    k = 15
    c = f.bars(k)[3]
    roll = f.rolling(k, p["n"])
    lg, sh = c > roll["prior_high"], c < roll["prior_low"]
    use = np.arange(c.shape[1]) < c.shape[1] - 3
    r, j = np.nonzero((lg | sh) & use & f.complete(k))
    side = np.where(lg[r, j], 1, -1)
    px = c[r, j]
    d = p["stop_atr"] * f.atr[r]
    return Signals(intents(r, bar_slot(j, k), side, px, directional(side, px - side * d), trail=d))


def atr_momentum(s: Sessions, f: Features, p: P) -> Signals:
    """Enter when price has travelled a set share of daily ATR from the open."""
    d = p["trigger"] * f.atr
    r = np.flatnonzero(np.isfinite(d))
    hi, lo = f.rth_open[r] + d[r], f.rth_open[r] - d[r]
    w = p["stop_atr"] * f.atr[r]
    return Signals(_bracket(s, r, RTH_OPEN, hi, lo, hi - w, lo + w, 0.0, slot(13, 30)))


def bollinger_reversion(s: Sessions, f: Features, p: P) -> Signals:
    k = p["bar"]
    c = f.bars(k)[3]
    roll = f.rolling(k, 20)
    with np.errstate(all="ignore"):
        z = (c - roll["mean"]) / roll["sd"]
    j_all = np.arange(c.shape[1])
    use = (j_all * k >= 15) & (j_all * k < N_RTH - 60)
    r, j = np.nonzero((np.abs(z) >= p["z"]) & use & f.complete(k))
    side = -np.sign(z[r, j])
    px = c[r, j]
    return Signals(intents(r, bar_slot(j, k), side, px, directional(side, px - side * 1.5 * roll["sd"][r, j]),
                           target=np.round(roll["mean"][r, j] * 4) / 4))


def squeeze(s: Sessions, f: Features, p: P) -> Signals:
    """Volatility compression: yesterday was the narrowest of n sessions; trade the 30-minute break."""
    n = p["nr"]
    rng = (f.day_high - f.day_low) / f.prev_close
    ok = np.zeros(len(s), bool)
    for i in range(n, len(s)):
        w = rng[i - n : i]
        ok[i] = np.isfinite(w).all() and w[-1] <= w.min()
    hi, lo = _or(f, p["minutes"])
    r = np.flatnonzero(ok)
    return Signals(_bracket(s, r, RTH_OPEN + p["minutes"] - 1, hi[r], lo[r], lo[r], hi[r], 0.0, slot(13, 0)))


def prior_day_break(s: Sessions, f: Features, p: P) -> Signals:
    ph, pl = s.prev[:, 1], s.prev[:, 2]
    r = np.flatnonzero((f.rth_open < ph) & (f.rth_open > pl))
    w = p["stop_atr"] * f.atr[r]
    q = RTH_OPEN + p["wait"] - 1
    inside = (f.cummax[r, p["wait"] - 1] <= ph[r]) & (f.cummin[r, p["wait"] - 1] >= pl[r])
    x = _bracket(s, r, q, ph[r], pl[r], ph[r] - w, pl[r] + w, p["target_r"], slot(13, 30))
    return Signals(x[np.r_[inside, inside]])


def prior_day_reject(s: Sessions, f: Features, p: P) -> Signals:
    """Failed break: a bar trades beyond the prior extreme and closes back inside."""
    k = p["bar"]
    _, h, l, c = f.bars(k)
    ph, pl = s.prev[:, 1:2], s.prev[:, 2:3]
    sh, lg = (h > ph) & (c < ph), (l < pl) & (c > pl)
    use = np.arange(c.shape[1]) * k < N_RTH - 75
    r, j = np.nonzero((sh ^ lg) & use & f.complete(k))
    side = np.where(lg[r, j], 1, -1)
    px = c[r, j]
    ext = np.where(side > 0, l[r, j], h[r, j])
    stop = directional(side, ext - side * 0.03 * f.atr[r])
    return Signals(intents(r, bar_slot(j, k), side, px, stop,
                           target=np.round((px + side * p["target_r"] * np.abs(px - stop)) * 4) / 4))


def overnight_break(s: Sessions, f: Features, p: P) -> Signals:
    hi, lo = f.on_high, f.on_low
    r = np.flatnonzero((f.rth_open < hi) & (f.rth_open > lo) & (s.o[:, RTH_OPEN] == f.rth_open))
    w = p["stop_atr"] * f.atr[r]
    q = RTH_OPEN + p["wait"] - 1
    inside = (f.cummax[r, p["wait"] - 1] <= hi[r]) & (f.cummin[r, p["wait"] - 1] >= lo[r])
    x = _bracket(s, r, q, hi[r], lo[r], hi[r] - w, lo[r] + w, 0.0, slot(13, 0))
    return Signals(x[np.r_[inside, inside]])


def opening_drive(s: Sessions, f: Features, p: P) -> Signals:
    """Strong first push that closes near its extreme."""
    m = p["minutes"]
    c, o = f.rth_c[:, m - 1], f.rth_open
    hi, lo = _or(f, m)
    side = np.sign(c - o)
    with np.errstate(all="ignore"):
        loc = np.where(side > 0, (c - lo) / (hi - lo), (hi - c) / (hi - lo))
    r = np.flatnonzero((np.abs(c - o) > p["drive_atr"] * f.atr) & (loc >= 0.75))
    stop = c - side * p["stop_atr"] * f.atr
    return Signals(intents(r, RTH_OPEN + m - 1, side[r], c[r], directional(side[r], stop[r])))


def pullback(s: Sessions, f: Features, p: P) -> Signals:
    """Trend by EMA slope and VWAP side; buy the first close back above the fast EMA after a dip."""
    k = p["bar"]
    c = f.bars(k)[3]
    e = np.arange(k - 1, N_RTH, k)
    fast, slow = f.ema(k, 9), f.ema(k, 34)
    vw = f.vwap[:, e]
    pc = np.c_[np.full(len(s), np.nan), c[:, :-1]]
    pf = np.c_[np.full(len(s), np.nan), fast[:, :-1]]
    lg = (fast > slow) & (c > vw) & (pc < pf) & (c > fast)
    sh = (fast < slow) & (c < vw) & (pc > pf) & (c < fast)
    use = (e >= 45) & (e < N_RTH - 60)
    r, j = np.nonzero((lg | sh) & use & f.complete(k))
    side = np.where(lg[r, j], 1, -1)
    px = c[r, j]
    stop = directional(side, px - side * p["stop_atr"] * f.atr[r])
    return Signals(intents(r, bar_slot(j, k), side, px, stop,
                           target=np.round((px + side * p["target_r"] * np.abs(px - stop)) * 4) / 4))


def regime_adaptive(s: Sessions, f: Features, p: P) -> Signals:
    """Follow the first hour after high-volatility days, fade VWAP stretches after low-volatility days."""
    atr_s, atr_l = f.atr_pct, np.full(len(s), np.nan)
    for i in range(100, len(s)):
        w = f.atr_pct[i - 100 : i]
        atr_l[i] = np.median(w[np.isfinite(w)]) if np.isfinite(w).any() else np.nan
    hot = atr_s > p["ratio"] * atr_l
    a = opening_drive(s, f, dict(minutes=60, drive_atr=0.15, stop_atr=0.35)).intents
    b = vwap_reversion(s, f, dict(z=p["z"], stop_sd=1.5)).intents
    known = np.isfinite(atr_l)
    return Signals(np.concatenate([a[hot[a["row"]] & known[a["row"]]], b[~hot[b["row"]] & known[b["row"]]]]))


def last_half_hour(s: Sessions, f: Features, p: P) -> Signals:
    """Gao, Han, Li & Zhou (2018): prior close to 10:00 ET predicts the final half hour."""
    q1, q2 = 29, N_RTH - 31
    r1 = f.rth_c[:, q1] / f.prev_close - 1
    side = np.sign(r1)
    if p["confirm"]:  # paper's second predictor: the penultimate half hour
        r12 = f.rth_c[:, q2] / f.rth_c[:, q2 - 30] - 1
        side = np.where(np.sign(r12) == side, side, 0)
    r = np.flatnonzero((side != 0) & (np.abs(r1) > p["min_atr"] * f.atr_pct))
    px = f.rth_c[r, q2]
    return Signals(intents(r, RTH_OPEN + q2, side[r], px, directional(side[r], px - side[r] * 0.3 * f.atr[r]),
                           exit_slot=EXIT))


def overnight_drift(s: Sessions, f: Features, p: P) -> Signals:
    """Boyarchenko, Larsen & Whelan (2023): long around the European open, 2-3 am Eastern."""
    q, x = {"narrow": (slot(0, 59), slot(2, 0)), "wide": (slot(22, 59), slot(2, 30))}[p["window"]]
    prev_ret = np.r_[np.nan, (f.rth_c[:-1, -1] / f.rth_open[:-1] - 1)]
    px = s.c[:, q]
    ok = np.isfinite(px)
    if p["after_selloff"]:
        ok &= prev_ret < 0
    r = np.flatnonzero(ok)
    return Signals(intents(r, q, 1, px[r], dn(px[r] - 0.4 * f.atr[r]), exit_slot=x))


def gap(s: Sessions, f: Features, p: P) -> Signals:
    """Original: opening gap, faded or followed after the first 15 minutes confirm the direction."""
    g = (f.rth_open - f.prev_close) / f.atr
    c = f.rth_c[:, 14]
    want = np.sign(g) * (1 if p["mode"] == "follow" else -1)
    conf = np.sign(c - f.rth_open) == want
    r = np.flatnonzero((np.abs(g) > p["min_gap"]) & conf & (want != 0))
    side = want[r]
    tgt = f.prev_close[r] if p["mode"] == "fade" else np.full(len(r), np.nan)
    tgt = np.where(side * (tgt - c[r]) > 0, tgt, np.nan)
    return Signals(intents(r, RTH_OPEN + 14, side, c[r], directional(side, c[r] - side * 0.3 * f.atr[r]), target=tgt))


def trend_aligned_orb(s: Sessions, f: Features, p: P) -> Signals:
    """Original: 30-minute breakout taken only in the direction of the daily trend."""
    hi, lo = _or(f, 30)
    r = np.arange(len(s))
    x = _bracket(s, r, RTH_OPEN + 29, hi, lo, lo, hi, 0.0, slot(13, 0))
    side = np.sign(f.prev_close - f.daily_ma(p["ma"]))
    keep = x["side"] == side[x["row"]]
    if p["long_only"]:
        keep &= x["side"] > 0
    return Signals(x[keep])


def multi_horizon(s: Sessions, f: Features, p: P) -> Signals:
    """Original: trade at 10:00 or 11:00 CT only when overnight, first-hour and VWAP signs all agree."""
    q = {"10:00": 89, "11:00": 149}[p["time"]]
    a = np.sign(f.rth_open - f.prev_close)
    b = np.sign(f.rth_c[:, q] - f.rth_open)
    c = np.sign(f.rth_c[:, q] - f.vwap[:, q])
    r = np.flatnonzero((a == b) & (b == c) & (a != 0))
    px = f.rth_c[r, q]
    return Signals(intents(r, RTH_OPEN + q, a[r], px, directional(a[r], px - a[r] * p["stop_atr"] * f.atr[r])))


def afternoon_vol_break(s: Sessions, f: Features, p: P) -> Signals:
    """Original: break of the quiet 11:00-13:00 CT lunch range, in force until the close."""
    a, b = slot(11, 0) - RTH_OPEN, slot(13, 0) - RTH_OPEN
    d = len(s)
    if s.now < RTH_OPEN + b - 1:  # today's range is not complete yet
        d -= 1
    w = slice(RTH_OPEN + a, RTH_OPEN + b)
    hi, lo = np.fmax.reduce(s.h[:d, w], axis=1), np.fmin.reduce(s.l[:d, w], axis=1)
    rel = (hi - lo) / f.atr[:d]
    r = np.flatnonzero(rel < p["max_rel"])
    return Signals(_bracket(s, r, RTH_OPEN + b - 1, hi[r], lo[r], lo[r], hi[r], p["target_r"], slot(14, 15)))


ZA = "Zarattini & Aziz, Can Day Trading Really Be Profitable?, SSRN 4416622, Apr 2023"
ZAB = "Zarattini, Aziz & Barbon, Beat the Market, SFI 24-97 / SSRN 4824172, May 2024"
GAO = "Gao, Han, Li & Zhou, Market Intraday Momentum, JFE 129(2), 2018"
BLW = "Boyarchenko, Larsen & Whelan, The Overnight Drift, RFS 36(9), 2023"
HLL = "Holmberg, Lonnbark & Lundstrom, FRL 10(1), 2013; Crabel (1990)"
STD = "Standard practitioner rule; no single authoritative source"

LIBRARY: list[Strategy] = [
    Strategy("orb", "Opening range breakout", "adapted", orb,
             dict(minutes=[5, 15, 30], stop=["opposite", "mid"], target_r=[0.0, 2.0]), HLL,
             "Early range marks overnight information; a break signals one-sided flow."),
    Strategy("orb_candle", "First-candle ORB (Zarattini-Aziz)", "published", orb_candle,
             dict(minutes=[5, 15], target_r=[3.0, 10.0]), ZA,
             "Direction of the first candle proxies for institutional imbalance at the open.",
             "Futures instead of QQQ/TQQQ; real costs; the paper assumes no slippage and 1% risk on a levered account."),
    Strategy("orb_vol", "ORB with volatility filter", "adapted", orb_vol,
             dict(minutes=[15, 30], regime=["narrow", "wide"], cut=[0.25, 0.40]), HLL,
             "Contraction precedes expansion, so range size should condition breakouts."),
    Strategy("noise_area", "Noise-area momentum (Zarattini-Aziz-Barbon)", "published", noise_area,
             dict(lookback=[14], band=[1.0, 1.5], hard_atr=[0.5, 1.0]), ZAB,
             "Moves beyond normal time-of-day noise reflect demand imbalance that persists to the close.",
             "NQ instead of SPY; adds a hard intrabar stop; risk-based size instead of volatility-target leverage.", 3),
    Strategy("vwap_reversion", "VWAP mean reversion", "adapted", vwap_reversion,
             dict(z=[2.0, 2.5], stop_sd=[1.0, 2.0]), STD,
             "Stretched prices revert as liquidity providers are paid to absorb flow.", max_trades=2),
    Strategy("vwap_trend", "VWAP trend continuation", "adapted", vwap_trend,
             dict(bar=[15, 30], min_atr=[0.0, 0.05]), "Zarattini & Aziz, VWAP: The Holy Grail for Day Trading Systems, 2023",
             "VWAP side marks who controls the session.", "15/30-minute checks instead of 1-minute, to limit turnover.", 3),
    Strategy("ma_trend", "Moving-average trend", "adapted", ma_trend,
             dict(fast=[8, 13], slow=[34, 55], stop_atr=[0.25, 0.5]), STD, "Return autocorrelation at multi-hour horizons.", max_trades=2),
    Strategy("donchian", "Donchian channel breakout", "adapted", donchian,
             dict(n=[13, 26, 52], stop_atr=[0.25, 0.5]), STD, "Channel breaks as trend initiation."),
    Strategy("atr_momentum", "ATR-based momentum", "adapted", atr_momentum,
             dict(trigger=[0.3, 0.5], stop_atr=[0.25, 0.4]), HLL, "Moves that are large for current volatility tend to continue."),
    Strategy("bollinger_reversion", "Bollinger Band mean reversion", "adapted", bollinger_reversion,
             dict(bar=[5, 15], z=[2.0, 2.5]), STD, "Short-horizon overreaction.", max_trades=2),
    Strategy("squeeze", "Volatility compression to expansion", "adapted", squeeze,
             dict(nr=[4, 7], minutes=[15, 30]), "Crabel (1990), NR4/NR7", "Volatility clusters and mean-reverts."),
    Strategy("prior_day_break", "Previous session high/low breakout", "adapted", prior_day_break,
             dict(wait=[5, 15], stop_atr=[0.25], target_r=[0.0, 2.0]), STD, "Stops cluster beyond visible extremes."),
    Strategy("prior_day_reject", "Previous session high/low rejection", "adapted", prior_day_reject,
             dict(bar=[5, 15], target_r=[1.5, 3.0]), STD, "Failed breaks trap late entrants.", max_trades=2),
    Strategy("overnight_break", "Overnight range breakout", "adapted", overnight_break,
             dict(wait=[5, 15], stop_atr=[0.25, 0.4]), STD, "Cash flow resolves the overnight balance area."),
    Strategy("opening_drive", "Opening drive continuation", "adapted", opening_drive,
             dict(minutes=[30, 60], drive_atr=[0.15, 0.3], stop_atr=[0.35]), STD, "Persistent early one-way flow."),
    Strategy("pullback", "Intraday pullback continuation", "adapted", pullback,
             dict(bar=[5, 15], stop_atr=[0.15, 0.25], target_r=[2.0]), STD, "Better entry price inside an established move.", max_trades=2),
    Strategy("regime_adaptive", "Regime-adaptive trend and reversion", "original", regime_adaptive,
             dict(ratio=[1.0, 1.2], z=[2.0, 2.5]), "Original", "Trend pays in high volatility, reversion in low.", max_trades=2),
    Strategy("last_half_hour", "Last half-hour momentum (Gao et al.)", "published", last_half_hour,
             dict(confirm=[False, True], min_atr=[0.0, 0.2]), GAO,
             "Late rebalancing and dealer hedging follow the day's early direction.",
             "NQ instead of SPY; exits 1 minute before the cash close; adds a stop."),
    Strategy("overnight_drift", "Overnight drift (Boyarchenko et al.)", "published", overnight_drift,
             dict(window=["narrow", "wide"], after_selloff=[False, True]), BLW,
             "Dealers are paid for carrying inventory until European traders arrive.",
             "Adds a stop. The authors' July 2026 follow-up reports flat returns in this window for 2021-25."),
    Strategy("gap", "Opening gap follow/fade", "original", gap,
             dict(mode=["follow", "fade"], min_gap=[0.2, 0.4]), "Original", "First 15 minutes show whether the gap is accepted."),
    Strategy("trend_aligned_orb", "Daily-trend-aligned ORB", "original", trend_aligned_orb,
             dict(ma=[20, 50], long_only=[False, True]), "Original", "Breakouts with the higher-timeframe trend fail less."),
    Strategy("multi_horizon", "Multi-horizon sign agreement", "original", multi_horizon,
             dict(time=["10:00", "11:00"], stop_atr=[0.25, 0.4]), "Original", "Agreement across independent horizons filters noise."),
    Strategy("lunch_break", "Lunch range breakout", "original", afternoon_vol_break,
             dict(max_rel=[0.25, 0.5], target_r=[0.0, 2.0]), "Original", "Volume returns after 13:00 CT and resolves the midday range."),
]
REGISTRY = {s.name: s for s in LIBRARY}
assert RTH_CLOSE - RTH_OPEN == N_RTH == 390
