"""Audit of the deflated Sharpe gate for the four SAFETY slots. Read-only: saved series in, printed numbers out.

Reproduces each saved value with the repository's code and with a separate rewrite of Bailey and Lopez de Prado (2014).
The "to pass" figures rearrange those same numbers. They are not gate results and change no rule.
"""

import json
from math import e, sqrt
from statistics import NormalDist

import numpy as np
import yaml

from atom8n import stats, validation
from atom8n.config import ROOT, data_dir, file_sha256, load_yaml
from atom8n.costs import CostModel
from atom8n.montecarlo import scaled
from atom8n.orchestrator import Research
from atom8n.strategies import LIBRARIES

Z, EULER, YEAR = NormalDist(), 0.5772156649015329, sqrt(252)


def stretch(n: float) -> float:
    """Expected best of n independent draws from a standard normal."""
    return (1 - EULER) * Z.inv_cdf(1 - 1 / n) + EULER * Z.inv_cdf(1 - 1 / (n * e))


def rewrite(d: np.ndarray, trial_sharpes: np.ndarray, n: int) -> dict[str, float]:
    """Everything per day, as in the paper. Only the printout is annual."""
    sr, x = d.mean() / d.std(ddof=1), (d - d.mean()) / d.std(ddof=1)
    hurdle = np.std(trial_sharpes, ddof=1) * stretch(n)
    se = sqrt(1 - (x**3).mean() * sr + ((x**4).mean() - 1) / 4 * sr**2) / sqrt(len(d) - 1)
    return {"sharpe": sr, "hurdle": hurdle, "se": se, "value": Z.cdf((sr - hurdle) / se)}


def main() -> None:
    R = Research(log=lambda *a: None, version=3)
    rows = R.year_rows(2017, 2022)
    lib = [(s, p) for v in LIBRARIES.values() for s in v for p in s.configs()]
    if not all((data_dir() / "cache" / f"{R.trial_id(s, p)}.npy").exists() for s, p in lib):
        raise SystemExit("a saved series is missing; rebuilding it would be a new backtest")
    m = np.column_stack([R.daily_r(R.trades(s, p), rows) for s, p in lib])
    sh = m.mean(0) / np.where(m.std(0, ddof=1) > 0, m.std(0, ddof=1), np.inf)
    day = {str(d): i for i, d in enumerate(R.s.dates[rows])}
    saved, pop = json.loads((ROOT / "research/vault/daily_r.json").read_text()), json.loads((ROOT / "research/vault/population.json").read_text())["candidates"]
    series = []
    for label, k in (("slot 1", "trend_vote"), ("slot 2, walk-forward", "vote_bounded"), ("slot 3", "multi_horizon")):
        d = np.zeros(len(rows))
        for x, r in saved[k].items():
            d[day[x]] = r
        series.append((label, d, pop[k]["now"]["trials"], pop[k]["now"]["deflated_sharpe"]))
    spec, res = yaml.safe_load((ROOT / "research/experiments/EXP-508.yaml").read_text()), json.loads((ROOT / "research/results/EXP-508.json").read_text())
    assert file_sha256(ROOT / spec["trades"]["file"]) == spec["trades"]["sha256"]
    t = np.load(ROOT / spec["trades"]["file"])
    t = t[np.isin(t["row"], rows)]
    d4 = validation.daily(t, scaled(t, CostModel.load("baseline", "MNQ"), R.ref)["r"], rows)[0]
    series.append(("slot 4", d4, res["trials"], next(g["value"] for g in res["gates"]["pro"] if g["name"] == "deflated Sharpe probability")))
    v, noise = float(np.std(sh, ddof=1)), 1 / sqrt(len(rows))
    more = int(load_yaml("vault.yaml")["limits"]["max_trials_per_round"]) * int(load_yaml("vault.yaml")["limits"]["max_rounds"])
    floor = v * sqrt((len(sh) - 1) / (len(sh) - 1 + more))  # every remaining trial landing exactly on the average
    print(f"{m.shape[1]} trial series, {len(rows)} days. Annual Sharpe of trials: mean {sh.mean() * YEAR:.3f}, spread {v * YEAR:.3f}; pure noise would give {noise * YEAR:.3f}. {np.mean(sh < 0):.0%} are negative")
    for label, d, n, want in series:
        a, code = rewrite(d, sh, n), stats.deflated_sharpe(d, sh, n)
        assert abs(a["value"] - code) < 1e-9 and abs(code - want) < 1e-6, label
        room = a["sharpe"] - Z.inv_cdf(0.95) * a["se"]
        print(f"{label:22} N={n} Sharpe {a['sharpe'] * YEAR:.2f} hurdle {a['hurdle'] * YEAR:.2f} error {a['se'] * YEAR:.2f} -> {code:.4f} (saved {want:.4f}). "
              f"To pass: Sharpe {(a['hurdle'] + Z.inv_cdf(0.95) * a['se']) * YEAR:.2f}, or trial spread {room / stretch(n) * YEAR:.2f}")
    print(f"Lowest spread the {more} settings still allowed could produce: {floor * YEAR:.2f}")


if __name__ == "__main__":
    main()
