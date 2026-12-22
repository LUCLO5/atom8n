"""Causal features. A value stored at (day, slot) uses bars up to and including that slot only."""

from __future__ import annotations

from functools import cached_property

import numpy as np

from .calendar import RTH_CLOSE, RTH_OPEN
from .data import Sessions

RTH = slice(RTH_OPEN, RTH_CLOSE)
N_RTH = RTH_CLOSE - RTH_OPEN


def ffill_rows(a: np.ndarray) -> np.ndarray:
    idx = np.where(np.isnan(a), 0, np.arange(a.shape[1]))
    np.maximum.accumulate(idx, axis=1, out=idx)
    return a[np.arange(a.shape[0])[:, None], idx]


def _nan(fn, a: np.ndarray, axis: int) -> np.ndarray:  # type: ignore[no-untyped-def]
    with np.errstate(all="ignore"):
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return fn(a, axis=axis)


def lagged_mean(x: np.ndarray, n: int) -> np.ndarray:
    """Mean of the previous n values, excluding today."""
    out = np.full(len(x), np.nan)
    if len(x) > n:
        w = np.lib.stride_tricks.sliding_window_view(x, n)
        out[n:] = _nan(np.nanmean, w[:-1], 1)
    return out


class Features:
    def __init__(self, s: Sessions) -> None:
        self.s = s

    @cached_property
    def day_high(self) -> np.ndarray:
        return _nan(np.nanmax, self.s.h[:, RTH], 1)

    @cached_property
    def day_low(self) -> np.ndarray:
        return _nan(np.nanmin, self.s.l[:, RTH], 1)

    @cached_property
    def prev_close(self) -> np.ndarray:
        """Prior cash close of the contract traded today."""
        return self.s.prev[:, 3]

    @cached_property
    def atr_pct(self) -> np.ndarray:
        """14-day average true range as a fraction of price, through yesterday."""
        pc = self.prev_close
        tr = (np.fmax(self.day_high, pc) - np.fmin(self.day_low, pc)) / pc
        return lagged_mean(tr, 14)

    @cached_property
    def atr(self) -> np.ndarray:
        return self.atr_pct * self.prev_close

    @cached_property
    def roll_factor(self) -> np.ndarray:
        """Cumulative ratio that makes prices continuous for INDICATORS only. Past values never change."""
        s = self.s
        last = ffill_rows(s.c)[:, -1]
        f = np.ones(len(s))
        if len(s) > 1:
            changed = s.symbols[1:] != s.symbols[:-1]
            r = np.where(changed, s.prev[1:, 4] / last[:-1], 1.0)
            f[1:] = np.where(np.isfinite(r), r, 1.0)
        return np.cumprod(f)

    @cached_property
    def rth_c(self) -> np.ndarray:
        return ffill_rows(self.s.c[:, RTH])

    @cached_property
    def rth_open(self) -> np.ndarray:
        o = self.s.o[:, RTH]
        return o[np.arange(len(o)), np.argmax(~np.isnan(o), axis=1)]

    @cached_property
    def _vw(self) -> tuple[np.ndarray, np.ndarray]:
        s = self.s
        tp = np.nan_to_num((s.h[:, RTH] + s.l[:, RTH] + s.c[:, RTH]) / 3)
        v = s.v[:, RTH].astype(float)
        cv = np.maximum(np.cumsum(v, 1), 1)
        m = np.cumsum(tp * v, 1) / cv
        base = np.nan_to_num(self.rth_open)[:, None]  # centre before squaring, for precision
        d = np.where(v > 0, tp - base, 0.0)
        var = np.cumsum(d * d * v, 1) / cv - (np.cumsum(d * v, 1) / cv) ** 2
        return np.where(np.cumsum(v, 1) > 0, m, np.nan), np.sqrt(np.maximum(var, 0))

    @property
    def vwap(self) -> np.ndarray:
        return self._vw[0]

    @property
    def vwap_sd(self) -> np.ndarray:
        return self._vw[1]

    @cached_property
    def cummax(self) -> np.ndarray:
        return np.fmax.accumulate(self.s.h[:, RTH], axis=1)

    @cached_property
    def cummin(self) -> np.ndarray:
        return np.fmin.accumulate(self.s.l[:, RTH], axis=1)

    @cached_property
    def on_high(self) -> np.ndarray:
        return _nan(np.nanmax, self.s.h[:, :RTH_OPEN], 1)

    @cached_property
    def on_low(self) -> np.ndarray:
        return _nan(np.nanmin, self.s.l[:, :RTH_OPEN], 1)

    def bars(self, k: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Cash-session k-minute O,H,L,C, shape (days, 390 // k)."""
        s, d = self.s, len(self.s)
        n = N_RTH // k
        h = _nan(np.nanmax, s.h[:, RTH].reshape(d, n, k), 2)
        l = _nan(np.nanmin, s.l[:, RTH].reshape(d, n, k), 2)
        c = self.rth_c.reshape(d, n, k)[:, :, -1]
        raw = s.o[:, RTH].reshape(d, n, k)
        o = np.take_along_axis(raw, np.argmax(~np.isnan(raw), axis=2)[:, :, None], 2)[:, :, 0]
        return o, h, l, c

    def complete(self, k: int) -> np.ndarray:
        """True where the k-minute bar has actually closed. Protects live use mid-bar."""
        ends = RTH_OPEN + np.arange(k - 1, N_RTH, k)
        out = np.ones((len(self.s), N_RTH // k), bool)
        out[-1] = ends <= self.s.now
        return out

    def flat(self, x: np.ndarray) -> np.ndarray:
        """Chain a per-day bar matrix across days on roll-continuous prices."""
        return (x / self.roll_factor[:, None]).ravel()

    def ema(self, k: int, span: int) -> np.ndarray:
        """EMA of k-minute closes running across sessions, returned in today's contract prices."""
        from scipy.signal import lfilter

        _, _, _, c = self.bars(k)
        x = self.flat(c)
        bad = np.isnan(x)
        if bad.any():
            idx = np.where(bad, 0, np.arange(len(x)))
            np.maximum.accumulate(idx, out=idx)
            x = x[idx]
            x = np.where(np.isnan(x), x[np.argmax(~np.isnan(x))], x)
        a = 2 / (span + 1)
        y, _ = lfilter([a], [1, a - 1], x, zi=[x[0] * (1 - a)])
        return y.reshape(c.shape) * self.roll_factor[:, None]

    def rolling(self, k: int, n: int) -> dict[str, np.ndarray]:
        """Rolling mean/sd of closes and prior-n high/low on k-minute bars, in today's prices."""
        _, h, l, c = self.bars(k)
        f = self.roll_factor[:, None]
        out = {}
        w = np.lib.stride_tricks.sliding_window_view
        x, hh, ll = self.flat(c), self.flat(h), self.flat(l)
        pad = np.full(n - 1, np.nan)
        out["mean"] = np.r_[pad, w(x, n).mean(1)].reshape(c.shape) * f
        out["sd"] = np.r_[pad, w(x, n).std(1)].reshape(c.shape) * f
        out["prior_high"] = np.r_[np.full(n, np.nan), w(hh, n).max(1)[:-1]].reshape(c.shape) * f
        out["prior_low"] = np.r_[np.full(n, np.nan), w(ll, n).min(1)[:-1]].reshape(c.shape) * f
        return out

    @cached_property
    def daily_adj_close(self) -> np.ndarray:
        return self.rth_c[:, -1] / self.roll_factor

    def daily_ma(self, n: int) -> np.ndarray:
        """n-day average of closes through yesterday, in today's contract prices."""
        return lagged_mean(self.daily_adj_close, n) * self.roll_factor
