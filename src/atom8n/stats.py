"""Statistics with selection-bias controls."""

from __future__ import annotations

import numpy as np
from scipy.stats import norm

EULER = 0.5772156649015329


def profit_factor(x: np.ndarray) -> float:
    g, b = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / b) if b > 0 else (float("inf") if g > 0 else float("nan"))


def sharpe(d: np.ndarray, ann: int = 252) -> float:
    sd = d.std(ddof=1) if len(d) > 1 else 0.0
    return float(d.mean() / sd * np.sqrt(ann)) if sd > 0 else 0.0


def t_stat(d: np.ndarray) -> float:
    sd = d.std(ddof=1) if len(d) > 1 else 0.0
    return float(d.mean() / sd * np.sqrt(len(d))) if sd > 0 else 0.0


def max_drawdown(d: np.ndarray) -> float:
    eq = np.r_[0.0, np.cumsum(d)]
    return float((np.maximum.accumulate(eq) - eq).max())


def losing_streak(x: np.ndarray) -> int:
    best = run = 0
    for v in x:
        run = run + 1 if v < 0 else 0
        best = max(best, run)
    return best


def stationary_index(n: int, size: int, block: float, rng: np.random.Generator, paths: int) -> np.ndarray:
    """Politis-Romano stationary bootstrap indices, shape (paths, size)."""
    new = rng.random((paths, size)) < 1 / block
    new[:, 0] = True
    start = rng.integers(0, n, (paths, size))
    pos = np.arange(size)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(start, last, 1) + pos - last) % n


def bootstrap_mean_per_trade(day_sum: np.ndarray, day_n: np.ndarray, rng: np.random.Generator, reps: int,
                             block: float = 5) -> np.ndarray:
    """Bootstrap distribution of mean result per trade, resampling whole days in blocks."""
    idx = stationary_index(len(day_sum), len(day_sum), block, rng, reps)
    return day_sum[idx].sum(1) / np.maximum(day_n[idx].sum(1), 1)


def probabilistic_sharpe(d: np.ndarray, benchmark: float) -> float:
    """P(true per-period Sharpe > benchmark), allowing for skew and fat tails."""
    n, sd = len(d), d.std(ddof=1)
    if n < 10 or sd == 0:
        return 0.0
    sr = d.mean() / sd
    z = (d - d.mean()) / sd
    g3, g4 = (z**3).mean(), (z**4).mean()
    return float(norm.cdf((sr - benchmark) * np.sqrt(n - 1) / np.sqrt(max(1e-12, 1 - g3 * sr + (g4 - 1) / 4 * sr**2))))


def deflated_sharpe(d: np.ndarray, trial_sharpes: np.ndarray, trials: int) -> float:
    """Bailey & Lopez de Prado (2014). `trial_sharpes` are per-period, one per attempted configuration."""
    if trials < 2:
        return probabilistic_sharpe(d, 0.0)
    v = float(np.std(trial_sharpes, ddof=1))
    e = np.e
    hurdle = v * ((1 - EULER) * norm.ppf(1 - 1 / trials) + EULER * norm.ppf(1 - 1 / (trials * e)))
    return probabilistic_sharpe(d, float(hurdle))


def spa_test(m: np.ndarray, rng: np.random.Generator, reps: int, block: float = 5) -> np.ndarray:
    """Studentised family-wise p-value per column (Hansen-style recentring, max statistic)."""
    n, k = m.shape
    mean, se = m.mean(0), m.std(0, ddof=1) / np.sqrt(n)
    se = np.where(se > 0, se, np.inf)
    t = mean / se
    centre = np.where(t >= -np.sqrt(2 * np.log(np.log(n))), mean, 0.0)
    top = np.empty(reps)
    for i in range(reps):
        idx = stationary_index(n, n, block, rng, 1)[0]
        w = np.bincount(idx, minlength=n).astype(float)
        top[i] = max(0.0, ((w @ m / n - centre) / se).max())
    return (top[:, None] >= t[None, :]).mean(0)


def wilson(k: float, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c, h = p + z * z / (2 * n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return float((c - h) / d), float((c + h) / d)
