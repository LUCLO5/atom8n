"""Reports for protocol v2, built from saved results of both research rounds."""

from __future__ import annotations

import json
import platform
from importlib.metadata import version
from typing import Any

from .config import CONFIG_DIR, ROOT, code_fingerprint, file_sha256
from .costs import CostModel
from .montecarlo import scaled
from .orchestrator import SIM_VERSION, Research, git_head, now
from .reporting import REPORTS, figure, order, overview, pct
from .rules import RuleSet
from .strategies import REGISTRY

LEAD = "trend_vote"


def sgn(v: float | None, d: int = 3) -> str:
    return "n/a" if v is None else f"{v:+.{d}f}"


def execution(R: Research, name: str) -> dict[str, float]:
    """How much worse fills could get before the edge is gone, and how often one bar hides the order of events."""
    t, _ = R.walk_forward(REGISTRY[name])
    x = scaled(t, CostModel.load("baseline", R.root), R.ref)
    return {"gross_points": float(x["gross"].mean()), "cost_points": float(x["cost"].mean()),
            "same_bar": float((t["in_slot"] == t["out_slot"]).mean())}


def comparison(v1: list[dict[str, Any]], v2: list[dict[str, Any]]) -> str:
    head = ("| Round | Strategy | Status | Trades | Net expectancy, R per trade (95% CI) | Profit factor | Max drawdown | OOS years positive | Pass probability | Failure probability | Rejection reason |\n"
            "|--:|---|---|--:|--:|--:|--:|--:|--:|--:|---|\n")
    out = []
    for r in order(v1 + v2):
        m, e = r["oos"], r["account"]["baseline"]["evaluation"]
        yr = [y["sum_r"] > 0 for y in r["regimes"]["years"].values()]
        k = 2 if r in v2 else 1
        fig = "figures_v2" if k == 2 else "figures"
        why = r["reasons"][:3]
        more = len(r["reasons"]) - 3
        out.append(f"| {k} | [{r['title']}]({fig}/{r['strategy']}.png) | {r['status']} | {m['trades']} | {m['mean_r']:+.3f} ({m['ci95'][0]:+.2f} to {m['ci95'][1]:+.2f}) "
                   f"| {m['profit_factor']:.2f} | {m['max_dd_r']:.0f}R | {sum(yr)}/{len(yr)} | {pct(e['p_pass'])} | {pct(e['p_fail_effective'])} "
                   f"| {'; '.join(why)}{f'; and {more} more' if more > 0 else ''} |")
    return head + "\n".join(out)


def build(R: Research) -> dict[str, Any]:
    v2, R1 = R.latest(), Research(log=lambda *a: None, version=1)
    v1 = R1.latest()
    if len(v2) != len(R.library) or len(v1) != len(R1.library):
        raise RuntimeError("verdicts incomplete; run: atom8n research run --protocol 1, then --protocol 2")
    figs = REPORTS / "figures_v2"
    figs.mkdir(parents=True, exist_ok=True)
    for r in v2:
        figure(R, r, figs / f"{r['strategy']}.png")
    overview(v2, figs / "overview.png")
    rows = R.year_rows(2017, 2022)
    ex = {r["strategy"]: execution(R, r["strategy"]) for r in v2}
    st = [r.get("stages", {}) for r in v2]
    trials = [t for t in R.trials.rows if t["protocol"] == R.protocol_hash and t.get("sim_version") == SIM_VERSION]
    n_dev = len({t["strategy"] for t in trials if (t["train"]["mean_r"] or -1) > 0})
    n_pos = sum(r["oos"]["mean_r"] > 0 for r in v2)
    n_ci = sum(r["oos"]["ci95"][0] > 0 for r in v2)
    counts = {s: sum(r["status"] == s for r in v2) for s in ("PASS", "FAIL", "INSUFFICIENT_DATA", "UNVERIFIED")}
    B = R.protocol["budget"]
    total = B["prior_configs"] + len(trials)
    man: dict[str, Any] = {
        "built": now(), "commit": git_head(), "code": code_fingerprint(), "protocol": R.protocol_hash, "data": R.data_hash, "sim_version": SIM_VERSION,
        "seed": R.seed, "python": platform.python_version(), "packages": {p: version(p) for p in ("numpy", "polars", "scipy", "matplotlib")},
        "configs": {p.name: file_sha256(p)[:16] for p in sorted(CONFIG_DIR.glob("*.yaml"))},
        "new_hypotheses": len(v2), "new_configurations": len(trials), "cumulative_configurations": total,
        "trials_counted_in_correction": total + B["exploration_looks"], "verdicts": counts,
        "stages": {"positive_in_training_at_some_setting": n_dev, "positive_out_of_sample": n_pos, "interval_above_zero": n_ci,
                   "all_single_strategy_tests": sum(s.get("statistical", False) for s in st), "multiple_testing": sum(s.get("multiple_testing", False) for s in st),
                   "account": sum(s.get("account", False) for s in st), "holdout_opened": sum(r["holdout_opened"] for r in v2), "validated": counts["PASS"]},
        "execution": ex,
    }
    (REPORTS / "manifest_v2.json").write_text(json.dumps(man, indent=1, default=float))
    (REPORTS / "STRATEGY_COMPARISON.md").write_text("\n".join([
        "# Strategy comparison, both research rounds", "", "**NO VALIDATED STRATEGY.**" if not counts["PASS"] else "**Validated strategies are marked PASS.**", "",
        f"{len(v1) + len(v2)} strategies, {total} settings. Walk-forward out of sample, {str(R.s.dates[rows[0]])} to {str(R.s.dates[rows[-1]])}.", "",
        comparison(v1, v2), "", "## Reading the table", "",
        "- **Order:** gates cleared, then the low end of the expectancy interval. Round 2 has 13 gates and round 1 had 9, so round 2 can rank higher on count.",
        "- **R** is one unit of planned risk, entry to stop.",
        "- **Costs:** $0.50 commission a side on MNQ, plus 1.0 point of slippage a side on market and stop fills at an index of 28,000. MNQ slippage is assumed, because the data holds NQ only.",
        "- **Pass and failure:** 4,000 simulated LucidPro 50K evaluations of up to 250 trading days, sized by the risk manager. Failure includes accounts too depleted to trade. The rest were still open.",
        "- **Simulation error** on pass and failure is about 1.5 points either way. It does not cover the chance that the backtest is wrong.", ""]))
    research(R, v2, man, ex)
    requirements(R, v2, ex)
    state(R, v1, v2, man)
    return {k: man[k] for k in ("new_hypotheses", "new_configurations", "trials_counted_in_correction", "verdicts", "stages")}


def research(R: Research, res: list[dict[str, Any]], man: dict[str, Any], ex: dict[str, Any]) -> None:
    s, best = man["stages"], order(res)[:5]
    dd = json.loads((REPORTS / "results_v2" / f"deep_dive_{LEAD}.json").read_text())
    lead = next(r for r in res if r["strategy"] == LEAD)
    o, y = dd["one_mnq"], lead["regimes"]["years"]
    L = ["# New strategy research", "", "## Outcome: " + ("NO VALIDATED STRATEGY" if not man["verdicts"]["PASS"] else "see PASS rows"), "",
         f"{man['new_hypotheses']} new hypotheses, {man['new_configurations']} settings. With round 1 and the exploratory statistics, "
         f"{man['trials_counted_in_correction']} trials count against every result. The 2023-2026 holdout was not opened.", "",
         "| Stage | Strategies left |", "|---|--:|", f"| Registered | {man['new_hypotheses']} |",
         f"| Made money in 2013-2018 at some setting | {s['positive_in_training_at_some_setting']} |",
         f"| Made money out of sample, 2017-2022 | {s['positive_out_of_sample']} |", f"| 95% interval above zero | {s['interval_above_zero']} |",
         f"| Passed every single-strategy test | {s['all_single_strategy_tests']} |", f"| Also survived the multiple-testing correction | {s['multiple_testing']} |",
         f"| Met the account gates with registered sizing | {s['account']} |", f"| Holdout opened | {s['holdout_opened']} |", f"| **Validated** | **{s['validated']}** |", "",
         "![Overview](figures_v2/overview.png)", "", "## Strongest candidates", "",
         "| Strategy | Expectancy (95% CI) | Profit factor | Adverse costs | SPA p | Deflated Sharpe | Pass / fail | Pass / fail, always 1 MNQ | Extra edge needed for 60% |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for r in best:
        m, a = r["oos"], r["account"]
        e, one = a["baseline"]["evaluation"], a["one_mnq"]["baseline"]
        need = "over +1R" if a["extra_r_needed"] is None else f"+{a['extra_r_needed']:.2f}R"
        L.append(f"| [{r['title']}](figures_v2/{r['strategy']}.png) | {m['mean_r']:+.3f}R ({m['ci95'][0]:+.2f} to {m['ci95'][1]:+.2f}) | {m['profit_factor']:.2f} | {m['adverse_mean_r']:+.3f}R "
                 f"| {r['robustness']['spa_p']:.2f} | {r['robustness']['deflated_sharpe']:.2f} | {pct(e['p_pass'])} / {pct(e['p_fail_effective'])} | {pct(one['p_pass'])} / {pct(one['p_fail_effective'])} | {need} |")
    b = o["250d_baseline"]
    L += ["", f"## The lead: {lead['title'].lower()}", "",
          "**Rule.** At 9:30 CT, five readings vote: price against the cash open, VWAP, the prior close, the 26-bar average of 15-minute closes and the 20-day average. If all five agree, enter that way. Stop 0.25 ATR. Exit 14:59 CT.", "",
          "**For it**", "",
          f"- Positive in all {len(y)} out-of-sample years: " + ", ".join(f"{k} {v['mean_r']:+.2f}R" for k, v in y.items()) + ".",
          f"- Family-wise p-value {dd['spa_p']:.3f} across both rounds. It clears that gate, and nothing in round 1 did.",
          "- All four settings were profitable. The walk-forward picked the same one every year.",
          f"- Entering 10 minutes late still gives {dd['latency_minutes']['10'] if '10' in dd['latency_minutes'] else dd['latency_minutes'][10]:+.2f}R.",
          f"- Average gross profit is {ex[LEAD]['gross_points']:.0f} points a trade against {ex[LEAD]['cost_points']:.1f} points of assumed cost, so it is not sensitive to MNQ slippage.", "",
          "**Against it**", "",
          f"- Deflated Sharpe probability is {dd['deflated_sharpe_registered']:.2f}; 0.95 is required. A more lenient version, which assumes the other trials were pure noise, gives {dd['deflated_sharpe_if_trials_were_pure_noise']:.2f}. It fails both.",
          f"- Ten of {dd['trades']} trades made {dd['share_of_profit_from_best_10']:.0%} of the profit. Without the best 20 the average falls from {dd['mean_r']:+.2f}R to {dd['mean_r_without_best']['20']:+.2f}R.",
          f"- 2013-2016 was close to flat ({dd['2013_2016_in_sample_mean_r']:+.3f}R).",
          f"- {y['2022']['mean_r']:+.2f}R came from 2022, a strongly trending bear market. Shorts made {lead['regimes']['short']['mean_r']:+.2f}R and longs {lead['regimes']['long']['mean_r']:+.2f}R.",
          "- It is a relative of round 1's multi-horizon rule, and I designed it after seeing round 1's results on the same years. Its record is not independent evidence.",
          f"- With registered sizing it passes {pct(lead['account']['baseline']['evaluation']['p_pass'])} of simulated evaluations. 60% is required.", "",
          "**One MNQ on every signal**", "",
          "The risk manager skips many of its best trades, because one contract's stop exceeds the budget once volatility rises. Taking one MNQ on every signal looks like this:", "",
          "| Assumption | Pass in 250 days | Fail or stall | Pass in 500 days | Fail or stall |", "|---|--:|--:|--:|--:|"]
    for k, nm in (("baseline", "Backtest as measured"), ("adverse", "Adverse costs"), ("severe", "Severe costs"), ("half_edge", "Half the edge is real"), ("no_edge", "No edge")):
        p, q = o[f"250d_{k}"], o[f"500d_{k}"]
        L.append(f"| {nm} | {pct(p['p_pass'])} | {pct(p['p_fail_effective'])} | {pct(q['p_pass'])} | {pct(q['p_fail_effective'])} |")
    z = dd["one_mnq_stop_dollars"]
    L += ["", f"This is **not** a pass. It was not the registered sizing, and it breaks the risk manager's own limits: the median stop is ${z['50']:,.0f}, one in ten is over ${z['90']:,.0f} and the largest was ${z['100']:,.0f}, "
          f"against $2,000 of room. The median pass takes {b['days_to_pass']['median']:.0f} trading days. If only half the edge is real, failing is about as likely as passing.", "",
          "## What did not work", "",
          "- **Fading.** Exhaustion, first-hour fades, z-score reversion and ATR extremes lost money, in line with round 1.",
          "- **Retests.** Waiting for a pullback to the broken range lost money. A likely reason is that the strongest breakouts never come back to fill the order.",
          "- **Learning models.** The daily ridge forecast made a little. The hourly one lost. The hidden Markov filter added nothing reliable.",
          "- **Patterns from exploration.** Five ideas drew on the 2013-2018 exploration. All averaged between -0.05R and +0.05R after costs.", "",
          "## Every hypothesis", "", "| Strategy | Family | Hypothesis | Status | Trades | Expectancy | Gates | Gross / cost, points | Closed in entry bar |", "|---|---|---|---|--:|--:|--:|--:|--:|"]
    for r in order(res):
        q = REGISTRY[r["strategy"]]
        g = r["gates"]
        cleared = f"{sum(x['ok'] for x in g)}/{len(g)}" if g else "n/a"
        L.append(f"| {r['title']} | {q.family} | {q.rationale} | {r['status']} | {r['oos']['trades']} | {r['oos']['mean_r']:+.3f}R | {cleared} "
                 f"| {ex[r['strategy']]['gross_points']:.1f} / {ex[r['strategy']]['cost_points']:.1f} | {ex[r['strategy']]['same_bar']:.0%} |")
    prox = [f"- **{REGISTRY[r['strategy']].title}:** {REGISTRY[r['strategy']].proxy}" for r in res if REGISTRY[r["strategy"]].proxy]
    L += ["", "Exact rules and grids: [registry_v2.json](../research/registry_v2.json). Reasons for each verdict: [STRATEGY_COMPARISON.md](STRATEGY_COMPARISON.md). Full metrics: [results_v2](results_v2).", "",
          "## Regimes, costs and settings", "",
          "| Strategy | Baseline | Adverse | Severe | One bar late | Low vol | Mid vol | High vol | Uptrend | Downtrend | Settings profitable | Losing streak p95 | Median days to pass |",
          "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for r in order(res):
        m, g, e = r["oos"], r["regimes"], r["account"]["baseline"]["evaluation"]
        md = e["days_to_pass"]["median"]
        L.append(f"| {r['title']} | {sgn(m['mean_r'])} | {sgn(m['adverse_mean_r'])} | {sgn(m['severe_mean_r'])} | {sgn(r['robustness']['one_bar_late_mean_r'])} | "
                 + " | ".join(sgn(g[k]["mean_r"]) for k in ("low_vol", "mid_vol", "high_vol", "uptrend", "downtrend"))
                 + f" | {pct(r['robustness']['grid_positive_share'])} | {e['losing_streak_p95']:.0f} | {'n/a' if md is None else round(md)} |")
    L += ["", "## Proxies", "", "Bars show price and volume only. These strategies rest on something bars cannot confirm:", "", *prox, "",
          "## How it was run", "", "- Hypotheses, grids and gates were committed and pushed before testing (commit `178dcc9`). No gate was loosened. The account gates now apply before the holdout, which is stricter.",
          "- 98 exploratory statistics from 2013-2018 count as trials.", "- 2013-2022 had already been used in round 1, so round 2 cannot be fully independent of it.",
          "- One simulator bug was found and fixed after the first verdicts. See [AMENDMENTS.md](../docs/AMENDMENTS.md).", ""]
    (REPORTS / "NEW_STRATEGY_RESEARCH.md").write_text("\n".join(L))


def requirements(R: Research, res: list[dict[str, Any]], ex: dict[str, Any]) -> None:
    lead = ex[LEAD]
    thin = [r["title"] for r in res if r["status"] == "INSUFFICIENT_DATA"]
    tight = sorted((r for r in res if ex[r["strategy"]]["same_bar"] >= 0.05), key=lambda r: -ex[r["strategy"]]["same_bar"])
    L = ["# Data requirements", "", "**Short answer:** only one purchase is justified now, and it is small. Buy more history, not finer data.", "",
         "| Priority | Data | What it settles |", "|--:|---|---|",
         "| 1 | NQ one-minute bars, 6 June 2010 to 31 December 2012 | A first unseen test of the trend committee, without spending the holdout |",
         "| 2 | MNQ one-minute bars, May 2019 on | Whether MNQ trades where NQ does. Needed before any strategy can be marked PASS for MNQ |",
         "| 3 | MNQ and NQ top-of-book quotes, a few sample weeks | Real spread and slippage, to replace the assumed costs |",
         "| Not now | One-second bars, trades, market depth | Nothing that is currently close to passing depends on them |", "",
         "## 1. Older NQ bars", "",
         "- **Question:** does the frozen trend committee rule (5 votes, 9:30 CT) make money on days nobody here has looked at?",
         "- **Why it is worth it:** about 650 sessions and perhaps 200 trades. That can count against the rule clearly. It can only support it weakly.",
         "- **Limits:** a calmer market than today's, and an older CME feed. Databento reports that some bars before 20 November 2015 include system-priced spread trades. This also touches our 2013-2015 data.",
         "- **Order:** dataset `GLBX.MDP3`, schema `ohlcv-1m`, symbol `NQ.FUT` (parent), CSV with zstd. Coverage starts 6 June 2010 ([Databento](https://databento.com/blog/CME-history-extended-to-2010)). Check the quoted price before you buy.", "",
         "## 2. MNQ bars", "",
         f"- **Question:** how far do MNQ fills differ from NQ? The lead earns {lead['gross_points']:.0f} points a trade before costs, and we assume {lead['cost_points']:.1f} points of cost. Even severe costs leave it positive.",
         "- **So** this data is needed to certify a strategy, not to rescue one.", "",
         "## 3. Quotes", "", "- **Question:** what is the real spread at 9:30 CT and when stops trigger?",
         "- **Matters most for** strategies that trade often for small gains. Those already fail at assumed costs.", "",
         "## Finer bars", "", "One-minute bars hide the order of events inside a minute. We always assume the worst order. The trades this can affect are those that close in the bar they opened:", "",
         "| Strategy | Closed in entry bar | Result |", "|---|--:|--:|",
         *[f"| {r['title']} | {ex[r['strategy']]['same_bar']:.0%} | {r['oos']['mean_r']:+.3f}R |" for r in tight[:8]], "",
         f"For the lead it is {lead['same_bar']:.1%}. One-second bars would be worth buying only if a strategy with a high share came close to passing.", "",
         "## Strategies that could not be judged", "", f"{', '.join(thin)}. Each trades too rarely to reach 200 out-of-sample trades. More years would help. Finer bars would not.", ""]
    (REPORTS / "DATA_REQUIREMENTS.md").write_text("\n".join(L))


def state(R: Research, v1: list[dict[str, Any]], v2: list[dict[str, Any]], man: dict[str, Any]) -> None:
    near = order(v2)[:5]
    unv = RuleSet.load()
    nl = "\n"
    s = man["stages"]
    txt = f"""# Research state

Generated by `atom8n report` at {man['built']}. Do not edit by hand.

## Where things stand

- **NO VALIDATED STRATEGY.** Live execution stays disabled.
- Protocols v1 and v2 are complete. No process is running.
- {len(v1) + len(v2)} strategies and {man['cumulative_configurations']} settings tested. {man['trials_counted_in_correction']} trials now count against any new idea.
- v2: {s['all_single_strategy_tests']} strategies passed every single-strategy test, {s['multiple_testing']} survived the multiple-testing correction, {s['account']} met the account gates.
- Holdout ({' to '.join(R.protocol['partitions']['holdout'])}): sealed, never opened.
- Remaining registered candidates: none.

## Closest to passing

{nl.join(f"- **{r['title']}** `{json.dumps(r['final_params'])}`: missed {'; '.join(r['reasons'])}" for r in near)}

Do not re-tune these on 2013-2022. That data has been seen twice.

## Data limits

- One-minute NQ bars only. No MNQ, trades, quotes or order book.
- A strategy traded in MNQ can reach UNVERIFIED at best until MNQ data is added.
- Databento lists an open issue for bars before 2015-11-20, which can include system-priced spread trades.

## Records

- Every setting: `research/ledger.jsonl`. Every verdict: `research/verdicts.jsonl`. Superseded rows are kept.
- Hypotheses as registered: `research/registry_v2.json`.
- Reports: `reports/NEW_STRATEGY_RESEARCH.md`, `reports/STRATEGY_COMPARISON.md`, `reports/DATA_REQUIREMENTS.md`, `reports/REPORT.md` (round 1).

## To verify before any live use

{nl.join(f"- `{k}`: {unv.raw['rules'][k].get('note', 'no official value found')}" for k in unv.unverified())}

## Resume

```bash
atom8n ingest --archive /path/to/GLBX-20261220-GWAL7SGEEV.zip
atom8n research run --protocol 1 --jobs 2     # skips finished work
atom8n research run --protocol 2 --jobs 2
python scripts/deep_dive.py trend_vote
atom8n report --protocol 1 && atom8n report --protocol 2
python scripts/crosscheck_real.py 2           # both simulators on real data
```

## Next

1. Get NQ bars for June 2010 to 2012 and run the frozen trend committee on them once. Write that test down first.
2. Decide whether to spend the holdout on that single frozen rule. This needs the owner's say-so: it can be done once.
3. Before any new strategies, write protocol v3 and carry {man['trials_counted_in_correction']} trials forward.
"""
    (ROOT / "RESEARCH_STATE.md").write_text(txt)
