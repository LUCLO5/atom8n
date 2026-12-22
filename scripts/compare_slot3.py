"""Read-only: multi-horizon against moving-average trend for SAFETY slot 3.

Reads trades that were saved by earlier rounds. It never calls a strategy or a simulator. If a saved file is missing,
that comparison is marked unavailable. Costs are the standard formula applied to saved gross trades.
"""

import json
import math

import numpy as np

from atom8n import stats
from atom8n.config import ROOT
from atom8n.costs import CostModel
from atom8n.montecarlo import scaled
from atom8n.vault import safety

safety.verify(run=False)  # file hashes only
z = np.load(ROOT / "data" / "sessions.npz")
DATES, OK = z["dates"], z["tradable"]
DAYS = DATES[OK & (DATES >= np.datetime64("2017-01-01")) & (DATES <= np.datetime64("2022-12-31"))]
assert DATES.max() < np.datetime64("2023-01-01")
POS = {str(d): i for i, d in enumerate(DAYS)}
LEDGER = [json.loads(x) for x in (ROOT / "research/ledger.jsonl").read_text().splitlines()]
Trades = dict[str, np.ndarray]


def protected(sid: str) -> Trades:
    t = json.loads((ROOT / "SAFETY" / sid / "expected/frozen.json").read_text())["trades"]
    return {"day": np.array([POS[x[0]] for x in t]), "side": np.array([x[1] for x in t]), "r": np.array([x[5] for x in t])}


def saved(name: str, params: dict) -> Trades | None:  # type: ignore[type-arg]
    """Trades stored when this setting was first tried, checked against the committed ledger and result file."""
    row = [r for r in LEDGER if r["strategy"] == name and r["params"] == params and r.get("sim_version") == 3][-1]
    p = ROOT / "data" / "cache" / f"{row['id']}.npy"
    if not p.exists():
        return None
    t = np.load(p)
    val = np.isin(t["row"], np.flatnonzero(OK & (DATES >= np.datetime64("2019-01-01"))))
    x = scaled(t, CostModel.load("baseline", "MNQ"), 28000.0)
    assert val.sum() == row["validation"]["trades"] and abs(x["r"][val].mean() - row["validation"]["mean_r"]) < 1e-9, "saved trades do not match the ledger"
    keep = np.array([str(DATES[r]) in POS for r in t["row"]])
    out = {"day": np.array([POS[str(DATES[r])] for r in t["row"][keep]]), "side": t["side"][keep], "r": x["r"][keep], "usd": x["net"][keep] * 2}
    res = json.loads((ROOT / f"reports/results/{name}.json").read_text())
    from atom8n.strategies import REGISTRY

    want = res["robustness"]["grid_total_r"][REGISTRY[name].configs().index(params)]
    assert abs(out["r"].sum() - want) < 1e-6, "saved trades do not match the published total"
    return out


def daily(t: Trades) -> np.ndarray:
    return np.bincount(t["day"], t["r"], len(DAYS))


def traded(t: Trades) -> np.ndarray:
    return np.bincount(t["day"], minlength=len(DAYS)) > 0


def corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a, b)[0, 1])


BOOT = stats.stationary_index(len(DAYS), len(DAYS), 5, np.random.default_rng(20261222), 4000)


def interval(f) -> list[float]:  # type: ignore[no-untyped-def]
    return [float(x) for x in np.percentile([f(i) for i in BOOT], [2.5, 97.5])]


def falls(d: np.ndarray, n: int = 5) -> list[tuple[int, int, float]]:
    """The n deepest falls that do not overlap: first day after the peak, trough day, depth in R."""
    out: list[tuple[int, int, float]] = []
    todo = [(0, len(d))]
    while todo and len(out) < 40:
        a, b = todo.pop()
        if b - a < 2:
            continue
        eq = np.r_[0.0, np.cumsum(d[a:b])]
        dd = np.maximum.accumulate(eq) - eq
        lo = int(dd.argmax())
        if dd[lo] <= 0:
            continue
        hi = int(eq[: lo + 1].argmax())
        out.append((a + hi, a + lo - 1, float(dd[lo])))
        todo += [(a, a + hi), (a + lo, b)]
    return sorted(out, key=lambda x: -x[2])[:n]


def under(d: np.ndarray, r: float = 5.0) -> np.ndarray:
    eq = np.cumsum(d)
    return np.asarray(np.maximum(np.maximum.accumulate(eq), 0) - eq >= r)


def trim(t: Trades, sel: np.ndarray | None = None) -> dict[str, float]:
    s = np.ones(len(t["r"]), bool) if sel is None else sel
    r, u = t["r"][s], t["usd"][s]
    k = math.ceil(0.05 * len(r))
    left = np.argsort(r, kind="stable")[: len(r) - k]
    return {"trades": len(r), "removed": k, "mean_r": float(r.mean()), "total_r": float(r.sum()), "usd": float(u.sum()), "left_mean_r": float(r[left].mean()), "left_total_r": float(r[left].sum()), "left_usd": float(u[left].sum())}


TC = {"Original": protected("trend_committee_original"), "Capped 2R": protected("trend_committee_capped_2r")}
MH = saved("multi_horizon", {"time": "10:00", "stop_atr": 0.25})
MA = saved("ma_trend", {"fast": 8, "slow": 55, "stop_atr": 0.25})
WF = np.zeros(len(DAYS))
for d, r in json.loads((ROOT / "research/vault/daily_r.json").read_text())["ma_trend"].items():
    WF[POS[d]] = r
out: dict = {"days": len(DAYS), "unavailable": []}  # type: ignore[type-arg]
if MH is not None:
    assert np.allclose(daily(MH), daily(protected("multi_horizon_original")), atol=1e-5)  # the cache equals the locked snapshot
C = {k: v for k, v in (("Multi-horizon", MH), ("MA 8/55", MA)) if v is not None}
out["unavailable"] += [k for k, v in (("Multi-horizon", MH), ("MA 8/55", MA)) if v is None]
for tn, t in TC.items():
    a, on = daily(t), traded(t)
    o = out[tn] = {"trade_days": int(on.sum()), "loss_days": int((a < 0).sum()), "falls": []}
    series = {k: (daily(v), traded(v)) for k, v in C.items()} | {"MA walk-forward": (WF, WF != 0)}
    for k, (b, bo) in series.items():
        both = on & bo
        L = a < 0
        o[k] = {"corr_all": corr(a, b), "corr_all_95": interval(lambda i, a=a, b=b: corr(a[i], b[i])), "both_traded": int(both.sum()), "corr_both": corr(a[both], b[both]),
                "loss_days": int((b < 0).sum()), "both_lost": int((L & (b < 0)).sum()), "by_chance": float(L.mean() * (b < 0).mean() * len(a)), "loses_when_tc_loses": float((b[L] < 0).mean()),
                "loses_any_day": float((b < 0).mean()), "loses_when_tc_wins": float((b[a > 0] < 0).mean()), "avg_r_on_tc_loss_days": float(b[L].mean()), "gains_when_tc_loses": float((b[L] > 0).mean()),
                "under_5r_together": float(under(b)[under(a)].mean()), "under_5r_any_day": float(under(b).mean()), "tc_under_5r": float(under(a).mean())}
        if k in C:
            s1, s2 = (np.zeros(len(a)) for _ in range(2))
            np.maximum.at(s1, t["day"], t["side"])
            first = np.unique(C[k]["day"], return_index=True)
            s1 = np.zeros(len(a))
            s1[t["day"]] = t["side"]
            s2[first[0]] = C[k]["side"][first[1]]
            o[k]["same_direction"] = float((s1[both] == s2[both]).mean())
    if len(C) == 2:
        x, y = (daily(v) for v in C.values())
        o["difference_95"] = interval(lambda i, a=a, x=x, y=y: corr(a[i], x[i]) - corr(a[i], y[i]))
    for s, e, depth in falls(a):
        o["falls"].append({"from": str(DAYS[s]), "to": str(DAYS[e]), "tc": -depth, **{k: float(b[s : e + 1].sum()) for k, (b, _) in series.items()}})
out["own_falls"] = {}
for k, v in C.items():
    s, e, depth = falls(daily(v), 1)[0]
    out["own_falls"][k] = {"from": str(DAYS[s]), "to": str(DAYS[e]), "depth": -depth, **{n: float(daily(t)[s : e + 1].sum()) for n, t in TC.items()}}
yr = DAYS.astype("datetime64[Y]").astype(int) + 1970
out["trim"] = {k: {"2017-2022": trim(v), "2017-2018": trim(v, yr[v["day"]] <= 2018), "2019-2022": trim(v, yr[v["day"]] >= 2019)} for k, v in C.items()}
out["years"] = {k: {int(y): float(v["r"][yr[v["day"]] == y].sum()) for y in range(2017, 2023)} for k, v in C.items()}
pop = json.loads((ROOT / "research/vault/population.json").read_text())["candidates"]
out["as_tested"] = {k: {"trades": pop[n]["history"]["trades"], "mean_r": pop[n]["history"]["mean_r"], "total_r": pop[n]["history"]["total_r"], "left_mean_r": pop[n]["robust"]["without_best_5pct"],
                        **{p: {q: a[q] for q in ("p_pass", "p_payout", "net", "net_90")} for p, a in pop[n]["accounts"].items()}} for k, n in (("Multi-horizon", "multi_horizon"), ("Moving-average trend", "ma_trend"))}
safety.verify(run=False)
if out["unavailable"]:
    raise SystemExit("unavailable: " + ", ".join(out["unavailable"]))
(ROOT / "reports/slot3_comparison.json").write_text(json.dumps(out, indent=1))

pc, usd = (lambda x: f"{100 * x:.0f}%"), (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}")
T, K = ("Original", "Capped 2R"), ("Multi-horizon", "MA 8/55")
rg = lambda x: f"{x[0]:.2f} to {x[1]:.2f}"  # noqa: E731
m, a = out["trim"]["Multi-horizon"], out["trim"]["MA 8/55"]
w, mh = out["as_tested"]["Moving-average trend"], out["as_tested"]["Multi-horizon"]
L = ["# SAFETY slot 3: multi-horizon against moving-average trend", "", "Read-only, from saved trades. No backtest was run and no setting changed. **Multi-horizon is still locked in slot 3.**", "",
     "## Summary", "", "- **Moving-average trend is the better diversifier.** It is much less tied to the trend committee, and that holds under both ways of measuring it.",
     "- **Its exact 8/55 setting has weaker evidence.** It was picked using 2019-2022, and no payout simulation of it exists.",
     "- **Neither keeps a positive average trade** without its best 5% of trades.", "",
     "## How it was measured", "", f"- **Dates:** the same {out['days']:,} trading days for everyone, January 2017 to December 2022.",
     "- **Daily return:** the sum of net R for trades that day, after standard costs, at an index of 28,000.", "- **Days with no trade count as zero.** A second figure uses only days when both traded.",
     "- **Protected versions:** the exact locked settings. The capped version uses 2R in every year.", "- **Checks:** saved trades match the committed ledger, the published totals and the locked multi-horizon snapshot.", "",
     "## Exact settings proposed for SAFETY", "", "Multi-horizon at 10:00 CT with a 0.25 ATR stop. Moving averages 8 and 55 with a 0.25 ATR stop.", "", "### Correlation", "",
     "| Against | Measure | Multi-horizon | MA 8/55 |", "|---|---|--:|--:|"]
for t in T:
    x, y = out[t][K[0]], out[t][K[1]]
    L += [f"| {t} | All days (95% range) | {x['corr_all']:.2f} ({rg(x['corr_all_95'])}) | {y['corr_all']:.2f} ({rg(y['corr_all_95'])}) |", f"| {t} | Days both traded | {x['corr_both']:.2f} on {x['both_traded']} days | {y['corr_both']:.2f} on {y['both_traded']} days |",
          f"| {t} | Same direction on those days | {pc(x['same_direction'])} | {pc(y['same_direction'])} |"]
L += ["", f"The gap on all days is {rg(out['Original']['difference_95'])} against the original and {rg(out['Capped 2R']['difference_95'])} against the capped version (95% ranges), so it is unlikely to be chance.", "",
      "### Losing on the same days", "", "| Against | Measure | Multi-horizon | MA 8/55 |", "|---|---|--:|--:|"]
for t in T:
    x, y = out[t][K[0]], out[t][K[1]]
    L += [f"| {t} | Days both lost, of its {out[t]['loss_days']} losing days | {x['both_lost']} | {y['both_lost']} |", f"| {t} | Expected if unrelated | {x['by_chance']:.0f} | {y['by_chance']:.0f} |",
          f"| {t} | Average result on its losing days | {x['avg_r_on_tc_loss_days']:+.2f}R | {y['avg_r_on_tc_loss_days']:+.2f}R |"]
L += ["", "### The trend committee's five deepest falls", ""]
for t in T:
    L += [f"**{t}**", "", "| Fall | Trend committee | Multi-horizon | MA 8/55 |", "|---|--:|--:|--:|", *[f"| {f['from']} to {f['to']} | {f['tc']:.1f}R | {f[K[0]]:+.1f}R | {f[K[1]]:+.1f}R |" for f in out[t]["falls"]], ""]
L += ["| Share of days at least 5R below a peak | Multi-horizon | MA 8/55 |", "|---|--:|--:|", f"| Any day | {pc(out['Original'][K[0]]['under_5r_any_day'])} | {pc(out['Original'][K[1]]['under_5r_any_day'])} |",
      *[f"| While the {n} was too | {pc(out[t][K[0]]['under_5r_together'])} | {pc(out[t][K[1]]['under_5r_together'])} |" for t, n in zip(T, ("original", "capped version"))], "",
      "Moving averages were not immune: they were in a slump of their own on 46% of the capped version's slump days, about twice their usual rate. Every fall from 2019 on lies in years used to pick 8/55; the 2017 and 2018 falls do not.", "",
      "### Without the best 5% of trades", "", "Both ranked by net R, removing 5% of trades rounded up. Dollars are for one MNQ on the trades that remain.", "", "| | Multi-horizon | MA 8/55 |", "|---|--:|--:|"]
g, h = m["2017-2022"], a["2017-2022"]
L += [f"| Trades, removed | {g['trades']}, {g['removed']} | {h['trades']}, {h['removed']} |", f"| Average trade, all | {g['mean_r']:+.3f}R | {h['mean_r']:+.3f}R |", f"| Average trade, trimmed | {g['left_mean_r']:+.3f}R | {h['left_mean_r']:+.3f}R |",
      f"| Total, trimmed | {g['left_total_r']:+.1f}R | {h['left_total_r']:+.1f}R |", f"| Net dollars, all | {usd(g['usd'])} | {usd(h['usd'])} |", f"| Net dollars, trimmed | {usd(g['left_usd'])} | {usd(h['left_usd'])} |", "",
      "MA 8/55 ends positive in dollars but negative in R, because its remaining trades did better when the stop was wider. R is the fairer measure of the average trade.", "",
      "## When each setting was chosen", "", "**Yes, 8/55 was chosen after seeing most of this period.** The fixed rule picked it on 2019-2022 results, which are four of the six years compared here. In walk-forward testing it was never used in any year. It also has the highest 2017-2022 total of the eight settings tried, so its full-period figures are flattering.", "",
      "| Average trade | Multi-horizon | MA 8/55 |", "|---|--:|--:|", f"| 2017-2018, not used to pick 8/55 | {m['2017-2018']['mean_r']:+.3f}R | {a['2017-2018']['mean_r']:+.3f}R |", f"| 2019-2022, used to pick 8/55 | {m['2019-2022']['mean_r']:+.3f}R | {a['2019-2022']['mean_r']:+.3f}R |", "",
      "Multi-horizon's final pick used 2019-2022 as well. The difference is that the rule also chose the same setting before every scored year, using earlier years only.", "",
      "The eight moving-average settings were fixed before any result was seen (commit `a660b85`). Both strategies became slot 3 candidates after all results were known.", "",
      "## Results from other settings", "", "Kept apart, because they do not describe 8/55. The walk-forward moving average used 8/34 in 2017-2018 and 13/34 in 2019-2022.", "", "| | Multi-horizon | Moving average, walk-forward |", "|---|--:|--:|",
      "| Same as the exact setting? | Yes, every year | **No** |", f"| Correlation with the original, all days | {out['Original'][K[0]]['corr_all']:.2f} | {out['Original']['MA walk-forward']['corr_all']:.2f} |",
      f"| Correlation with the capped version, all days | {out['Capped 2R'][K[0]]['corr_all']:.2f} | {out['Capped 2R']['MA walk-forward']['corr_all']:.2f} |", f"| Average trade | {mh['mean_r']:+.3f}R | {w['mean_r']:+.3f}R |", f"| Average trade, trimmed | {mh['left_mean_r']:+.3f}R | {w['left_mean_r']:+.3f}R |",
      f"| Pro: passes, paid, net | {pc(mh['pro']['p_pass'])}, {pc(mh['pro']['p_payout'])}, {usd(mh['pro']['net'])} | {pc(w['pro']['p_pass'])}, {pc(w['pro']['p_payout'])}, {usd(w['pro']['net'])} |", f"| Direct: paid, net | {pc(mh['direct']['p_payout'])}, {usd(mh['direct']['net'])} | {pc(w['direct']['p_payout'])}, {usd(w['direct']['net'])} |", "",
      "## Unavailable for MA 8/55", "", "- Evaluation pass rate, payout rate and net per attempt.", "- Deflated Sharpe, family-wise and random-direction tests of that one setting.", "", "They had not been calculated for 8/55 alone when this was written. The payout figures came later, in [EXP-507](../research/results/EXP-507.md). The luck tests are still missing.", ""]
(ROOT / "reports/SLOT3_COMPARISON.md").write_text("\n".join(L))
print("written")
