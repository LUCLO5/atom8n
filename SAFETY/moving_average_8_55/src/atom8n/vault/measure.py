"""One set of measurements for every candidate, parent or child, on identical days, costs and simulated accounts."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from typing import Any

import numpy as np

from .. import stats, validation
from ..costs import CostModel
from ..data import Sessions
from ..features import Features
from ..montecarlo import DayTable, day_table, draw_days, scaled
from ..payout import PRODUCTS, Policy, edge_scaled, simulate, summary
from ..rules import RuleSet

SCENARIOS = ("baseline", "adverse", "half_edge", "no_edge")


@dataclass
class Bench:
    """Everything held constant when candidates are compared."""

    s: Sessions
    f: Features
    rows: np.ndarray  # scored days
    train_rows: np.ndarray
    seed: int
    ref: float
    horizon: int
    block: int
    cfg: dict[str, Any]  # vault.yaml "measure"

    @cached_property
    def draws(self) -> np.ndarray:
        return draw_days(len(self.rows), self.horizon, self.block, self.cfg["paths"], self.seed)

    @cached_property
    def history_draws(self) -> np.ndarray:
        """Resample the history itself, then draw accounts from each resampled history. Shared by every candidate."""
        n, H, m = len(self.rows), self.cfg["history_draws"], self.cfg["paths_per_history"]
        rng = np.random.default_rng(self.seed + 7)
        outer = stats.stationary_index(n, n, self.block, rng, H)
        inner = stats.stationary_index(n, self.horizon, self.block, rng, H * m)
        return np.take_along_axis(np.repeat(outer, m, 0), inner, 1)

    def tables(self, t: np.ndarray) -> dict[str, DayTable]:
        def tb(sc: str) -> DayTable:
            return day_table(t, self.rows, CostModel.load(sc, "MNQ"), self.ref, self.f.atr_pct, {"enabled": False})

        b = tb("baseline")
        return {"baseline": b, "adverse": tb("adverse"), "half_edge": edge_scaled(b, 0.5), "no_edge": edge_scaled(b, 0.0)}

    def policy(self) -> Policy:
        return Policy("vault", contracts=int(self.cfg["contracts"]))

    def daily_r(self, t: np.ndarray) -> np.ndarray:
        return validation.daily(t, scaled(t, CostModel.load("baseline", "MNQ"), self.ref)["r"], self.rows)[0] if len(t) else np.zeros(len(self.rows))

    def daily_dollars(self, t: np.ndarray) -> np.ndarray:
        return validation.daily(t, scaled(t, CostModel.load("baseline", "MNQ"), self.ref)["net"] * 2, self.rows)[0] if len(t) else np.zeros(len(self.rows))


def effective_n(x: np.ndarray, lags: int = 10) -> float:
    """Trades, discounted for results that move together. Never more than the trades themselves."""
    n = len(x)
    if n < 20 or x.std() == 0:
        return float(n)
    z = x - x.mean()
    rho = [float((z[k:] * z[:-k]).mean() / (z @ z / n)) * (1 - k / (lags + 1)) for k in range(1, lags + 1)]
    return float(n / max(1.0, 1 + 2 * sum(rho)))


def spread(per_history: np.ndarray, noise_var: float) -> tuple[float, float]:
    """Mean and standard deviation across histories, with the simulation's own noise taken out."""
    return float(per_history.mean()), float(np.sqrt(max(0.0, per_history.var(ddof=1) - noise_var)))


def by_history(b: Bench, tb: DayTable, prod: str) -> dict[str, np.ndarray]:
    """Outcome of every account, shaped (resampled histories, accounts)."""
    rules = RuleSet.load(PRODUCTS[prod])
    r = simulate(tb, b.history_draws, rules, b.policy(), "MNQ")
    paid = r["first_pay"] > 0
    out = {"net": r["cash"] - float(rules["purchase_price"]), "paid": paid, "lost": (r["breached"] | r["lapsed"]) & ~paid, "passed": r["pass_day"] > 0, "drawdown": r["dd"]}
    return {k: v.reshape(b.cfg["history_draws"], b.cfg["paths_per_history"]) for k, v in out.items()}


def net_by_history(b: Bench, tb: DayTable, prod: str) -> tuple[np.ndarray, np.ndarray]:
    h = by_history(b, tb, prod)
    return h["net"], h["paid"]


def history_sd(x: np.ndarray) -> float:
    """How far the average moves when the trade history changes, with simulation noise removed."""
    x = x.astype(float)
    return spread(x.mean(1), float(x.var(1, ddof=1).mean() / x.shape[1]))[1]


def account(b: Bench, tbs: dict[str, DayTable], prod: str) -> dict[str, Any]:
    """Point figures, with two separate errors: `*_90` for the trade history, `sim_error` for the number of accounts simulated."""
    rules = RuleSet.load(PRODUCTS[prod])
    raw = simulate(tbs["baseline"], b.draws, rules, b.policy(), "MNQ")
    s = {"baseline": summary(raw, rules)} | {k: summary(simulate(tbs[k], b.draws, rules, b.policy(), "MNQ"), rules) for k in SCENARIOS[1:]}
    h = by_history(b, tbs["baseline"], prod)
    m = h["net"].shape[1]
    _, sd = spread(h["net"].mean(1), float(h["net"].var(1, ddof=1).mean() / m))
    pm = h["paid"].mean(1)
    _, psd = spread(pm, float((pm * (1 - pm)).mean() / m))
    x = s["baseline"]
    n, dd = len(raw["dd"]), np.sort(raw["dd"])
    share = lambda p, w: [max(0.0, p - 1.645 * w), min(1.0, p + 1.645 * w)]  # noqa: E731
    noise = lambda p: float(np.sqrt(p * (1 - p) / n))  # noqa: E731
    mid = 1.645 * np.sqrt(n) / 2
    return {
        "p_pass": x.get("p_pass"), "p_payout": x["p_payout"], "p_payout_90": share(x["p_payout"], psd),
        "p_lost": x["p_fail_before_payout"], "p_open": x["p_open"], "net": x["expected_net"], "net_90": [x["expected_net"] - 1.645 * sd, x["expected_net"] + 1.645 * sd],
        "net_sd_history": sd, "p_net_loss": x["p_net_loss"], "net_adverse": s["adverse"]["expected_net"], "p_payout_adverse": s["adverse"]["p_payout"],
        "net_half_edge": s["half_edge"]["expected_net"], "p_payout_half_edge": s["half_edge"]["p_payout"], "net_no_edge": s["no_edge"]["expected_net"], "p_payout_no_edge": s["no_edge"]["p_payout"],
        "drawdown": x["drawdown"], "days_to_payout": x["days_to_payout"], "rules": rules_version(prod),
        "p_pass_90": share(x["p_pass"], history_sd(h["passed"])) if x.get("p_pass") is not None else None, "p_lost_90": share(x["p_fail_before_payout"], history_sd(h["lost"])),
        "drawdown_mean": float(dd.mean()), "drawdown_mean_90": [float(dd.mean() + k * 1.645 * history_sd(h["drawdown"])) for k in (-1, 1)],
        "sim_error": {"accounts": n, "net_se": x["expected_net_se"], "p_payout_se": noise(x["p_payout"]), "p_lost_se": noise(x["p_fail_before_payout"]),
                      "p_pass_se": noise(x["p_pass"]) if x.get("p_pass") is not None else None, "drawdown_mean_se": float(dd.std(ddof=1) / np.sqrt(n)),
                      "drawdown_median_90": [float(dd[int(n / 2 - mid)]), float(dd[int(np.ceil(n / 2 + mid)) - 1])]},
    }


def rules_version(prod: str) -> str:
    """Name, reading date and content hash of the account rules in force."""
    from ..config import CONFIG_DIR, file_sha256

    r = RuleSet.load(PRODUCTS[prod])
    return f"{r.raw['name']} / {r.raw['retrieved']} / {file_sha256(CONFIG_DIR / PRODUCTS[prod])[:12]}"


def measure(b: Bench, t: np.ndarray) -> dict[str, Any]:
    """`t` holds one-contract trades on the scored days."""
    t = t[np.isin(t["row"], b.rows)]
    m = validation.metrics(t, b.rows, "MNQ", b.ref, b.seed, 2000)
    out: dict[str, Any] = {"history": m}
    if m["trades"] < 30:
        return out | {"accounts": {}}
    r = scaled(t, CostModel.load("baseline", "MNQ"), b.ref)["r"]
    reg = validation.regimes(t, r, b.s, b.f, b.train_rows)
    years = reg["years"]
    best = max(years, key=lambda y: years[y]["sum_r"])
    yr = b.s.dates[t["row"]].astype("datetime64[Y]").astype(int) + 1970
    cut = np.sort(r)[: len(r) - int(np.ceil(0.05 * len(r)))]
    span = len(b.rows) / 252
    sr = m["sharpe_daily"]
    from scipy.stats import norm

    m["max_dd_dollars"] = stats.max_drawdown(b.daily_dollars(t))
    out["robust"] = {
        "effective_trades": effective_n(r), "without_best_5pct": float(cut.mean()), "without_best_year": float(r[yr != best].mean()) if (yr != best).any() else None,
        "best_year": int(best), "positive_years": float(np.mean([y["sum_r"] > 0 for y in years.values()])),
        "worst_regime": min((reg[k]["mean_r"] for k in ("low_vol", "mid_vol", "high_vol", "uptrend", "downtrend") if reg[k]["n"] >= 30), default=None),
        "power_if_real": float(norm.cdf(sr * np.sqrt(span) - 1.645)), "power_if_half": float(norm.cdf(sr / 2 * np.sqrt(span) - 1.645)),
    }
    out["regimes"] = reg
    tbs = b.tables(t)
    out["accounts"] = {p: account(b, tbs, p) for p in PRODUCTS}
    return out


def paired(b: Bench, child: np.ndarray, parent: np.ndarray, prod: str) -> dict[str, float]:
    """Child minus unchanged parent, on the same resampled histories and the same simulated accounts."""
    a, _ = net_by_history(b, b.tables(child)["baseline"], prod)
    c, _ = net_by_history(b, b.tables(parent)["baseline"], prod)
    d = a - c
    gain, sd = spread(d.mean(1), 0.0)  # keep the simulation noise here: it only makes the test harder to pass
    from scipy.stats import norm

    dd = b.daily_dollars(child) - b.daily_dollars(parent)
    boot = dd[stats.stationary_index(len(dd), len(dd), b.block, np.random.default_rng(b.seed + 11), 2000)].mean(1)
    return {"gain": gain, "sd": sd, "p_value": float(norm.sf(gain / sd)) if sd > 0 else 1.0,
            "daily_dollars": float(dd.mean()), "daily_low": float(np.percentile(boot, 5)), "daily_high": float(np.percentile(boot, 95))}
