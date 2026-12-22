"""Causal indicators on completed k-minute cash-session bars, chained across days.

Everything is computed on roll-continuous prices and returned in today's contract prices where it is a
price level. Index i never uses a bar after i. Unfinished bars are masked by Features.complete.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

from ..calendar import RTH_OPEN
from ..features import RTH, Features

W = np.lib.stride_tricks.sliding_window_view


def fill(x: np.ndarray) -> np.ndarray:
    bad = np.isnan(x)
    if not bad.any():
        return x
    i = np.where(bad, 0, np.arange(len(x)))
    np.maximum.accumulate(i, out=i)
    y = x[i]
    return np.where(np.isnan(y), y[np.argmax(~np.isnan(y))], y)


def lag(x: np.ndarray, n: int = 1) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) > n:
        out[n:] = x[:-n]
    return out


def roll(fn, x: np.ndarray, n: int) -> np.ndarray:  # type: ignore[no-untyped-def]
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1 :] = fn(W(x, n), 1)
    return out


def wilder(x: np.ndarray, n: int) -> np.ndarray:
    y, _ = lfilter([1 / n], [1, 1 / n - 1], x, zi=[x[0] * (1 - 1 / n)])
    return y


class Bars:
    def __init__(self, f: Features, k: int) -> None:
        self.f, self.k = f, k
        o, h, l, c = f.bars(k)
        self.shape = c.shape
        self.rf = f.roll_factor[:, None]
        self.C = c
        self.H, self.L, self.O = (np.where(np.isnan(x), c, x) for x in (h, l, o))
        self.c, self.h, self.l, self.o = (fill(f.flat(x)) for x in (self.C, self.H, self.L, self.O))
        d = len(f.s)
        self.V = f.s.v[:, RTH].reshape(d, c.shape[1], k).sum(2).astype(float)
        self.done = f.complete(k)
        self.end = np.arange(k - 1, 390, k)  # minute of the cash session at which each bar closes

    def px(self, x: np.ndarray) -> np.ndarray:
        return x.reshape(self.shape) * self.rf

    def mat(self, x: np.ndarray) -> np.ndarray:
        return x.reshape(self.shape)

    def ema(self, n: int) -> np.ndarray:
        a = 2 / (n + 1)
        y, _ = lfilter([a], [1, a - 1], self.c, zi=[self.c[0] * (1 - a)])
        return y

    def tr(self) -> np.ndarray:
        p = np.r_[self.c[0], self.c[:-1]]
        return np.maximum(self.h, p) - np.minimum(self.l, p)

    def rsi(self, n: int) -> np.ndarray:
        d = np.diff(self.c, prepend=self.c[0])
        u, w = wilder(np.maximum(d, 0), n), wilder(np.maximum(-d, 0), n)
        return 100 * u / np.maximum(u + w, 1e-12)

    def adx(self, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        up, dn = np.diff(self.h, prepend=self.h[0]), -np.diff(self.l, prepend=self.l[0])
        a = np.maximum(wilder(self.tr(), n), 1e-9)
        p = 100 * wilder(np.where((up > dn) & (up > 0), up, 0.0), n) / a
        m = 100 * wilder(np.where((dn > up) & (dn > 0), dn, 0.0), n) / a
        return wilder(100 * np.abs(p - m) / np.maximum(p + m, 1e-9), n), p, m

    def efficiency(self, n: int) -> np.ndarray:
        path = roll(np.sum, np.abs(np.diff(self.c, prepend=self.c[0])), n)
        return np.abs(self.c - lag(self.c, n)) / np.maximum(path, 1e-9)

    def slope(self, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Rolling least-squares slope per bar, fitted value now, and residual deviation."""
        t = np.arange(n) - (n - 1) / 2
        b, fit, sd = (np.full(len(self.c), np.nan) for _ in range(3))
        w = W(self.c, n)
        m = w.mean(1)
        s = (w @ t) / (t @ t)
        b[n - 1 :], fit[n - 1 :] = s, m + s * t[-1]
        sd[n - 1 :] = np.sqrt(np.maximum(w.var(1) - s**2 * (t @ t) / n, 0))
        return b, fit, sd

    def kama(self, n: int = 10, fast: int = 2, slow: int = 30) -> np.ndarray:
        er = np.nan_to_num(self.efficiency(n))
        sc = (er * (2 / (fast + 1) - 2 / (slow + 1)) + 2 / (slow + 1)) ** 2
        out, y = np.empty(len(self.c)), float(self.c[0])
        for i, (x, a) in enumerate(zip(self.c.tolist(), sc.tolist())):
            y += a * (x - y)
            out[i] = y
        return out

    def relvol(self, n: int = 20) -> np.ndarray:
        """Volume against the mean of the same time of day over the previous n sessions."""
        out = np.full(self.shape, np.nan)
        if self.shape[0] > n:
            cs = np.cumsum(self.V, 0)
            prior = (cs[n - 1 : -1] - np.r_[np.zeros((1, self.shape[1])), cs[: -n - 1]]) / n
            out[n:] = self.V[n:] / np.maximum(prior, 1)
        return out


def bars(f: Features, k: int) -> Bars:
    cache = f.__dict__.setdefault("_bars", {})
    if k not in cache:
        cache[k] = Bars(f, k)
    return cache[k]


def session_vwap(f: Features) -> np.ndarray:
    """VWAP anchored at the 17:00 CT session open, read at every cash-session minute."""
    s = f.s
    tp, v = np.nan_to_num((s.h + s.l + s.c) / 3), s.v.astype(float)
    cv = np.cumsum(v, 1)
    return np.where(cv > 0, np.cumsum(tp * v, 1) / np.maximum(cv, 1), np.nan)[:, RTH]


def day_stat(f: Features, x: np.ndarray, back: int = 1) -> np.ndarray:
    """A price level from `back` sessions ago, restated in today's contract prices."""
    return lag(x / f.roll_factor, back) * f.roll_factor


def pre_open(f: Features) -> np.ndarray:
    return f.s.c[:, RTH_OPEN - 1]
