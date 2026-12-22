"""Reports built only from saved results. Nothing here recomputes or filters an outcome."""

from __future__ import annotations

import json
import platform
from importlib.metadata import version
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .config import CONFIG_DIR, ROOT, code_fingerprint, file_sha256
from .costs import CostModel
from .montecarlo import scaled
from .orchestrator import SIM_VERSION, Research, git_head, now
from .rules import RuleSet
from .strategies import LIBRARY, REGISTRY

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
REPORTS = ROOT / "reports"


def order(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rank by gates cleared, then by the pessimistic end of the edge estimate. Never by profit or speed."""
    rank = {"PASS": 0, "UNVERIFIED": 1, "FAIL": 2, "INSUFFICIENT_DATA": 3}
    return sorted(results, key=lambda r: (rank[r["status"]], -sum(g["ok"] for g in r["gates"]), -r["oos"]["ci95"][0]))


def _axes(ax: Any, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=10, color=INK, fontweight="bold")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def figure(R: Research, r: dict[str, Any], out: Path) -> None:
    w = R.protocol["walk_forward"]
    rows = R.year_rows(w["first_test_year"], w["last_test_year"])
    st = REGISTRY[r["strategy"]]
    t, _ = R.walk_forward(st)
    x = scaled(t, CostModel.load("baseline", R.root), R.ref)["r"]
    d = R.daily_r(t, rows)
    dates = R.s.dates[rows].astype("datetime64[D]").astype(object)
    eq = np.cumsum(d)
    fig, ax = plt.subplots(2, 3, figsize=(14, 7.2), facecolor="white")
    a = ax[0, 0]
    a.plot(dates, eq, color=BLUE, lw=1.6)
    a.axhline(0, color=MUTED, lw=0.8)
    _axes(a, "Cumulative result after costs (R)")
    a = ax[0, 1]
    dd = eq - np.maximum.accumulate(np.r_[0, eq])[1:]
    a.fill_between(dates, dd, 0, color=BLUE, alpha=0.25, lw=0)
    a.plot(dates, dd, color=BLUE, lw=1)
    _axes(a, "Drawdown (R)")
    a = ax[0, 2]
    m = np.array([f"{v:%Y-%m}" for v in dates])
    ym = np.unique(m)
    v = np.array([d[m == k].sum() for k in ym])
    a.bar(range(len(ym)), v, color=np.where(v >= 0, BLUE, ORANGE), width=0.8)
    a.set_xticks(range(0, len(ym), 12), [k[:4] for k in ym[::12]])
    _axes(a, "Monthly result (R)")
    a = ax[1, 0]
    a.hist(np.clip(x, -2, 6), bins=48, color=BLUE, edgecolor="white", lw=0.6)
    a.axvline(0, color=MUTED, lw=0.8)
    _axes(a, "Trade results (R, clipped to -2..6)")
    a = ax[1, 1]
    g = r["robustness"]["grid_total_r"]
    a.barh(range(len(g)), g, color=[BLUE if z >= 0 else ORANGE for z in g], height=0.7)
    a.set_yticks(range(len(g)), [", ".join(str(z) for z in p.values()) for p in st.configs()], fontsize=7)
    a.axvline(0, color=MUTED, lw=0.8)
    _axes(a, "Parameter sensitivity: total R by setting")
    a.grid(axis="x", color=GRID, lw=0.8)
    a.grid(axis="y", visible=False)
    a = ax[1, 2]
    z = r["account"]["size_sensitivity"]
    k = list(z)
    a.plot(range(len(k)), [z[i]["p_pass"] * 100 for i in k], color=BLUE, lw=2, marker="o", ms=6, label="Passes")
    a.plot(range(len(k)), [z[i]["p_fail_effective"] * 100 for i in k], color=ORANGE, lw=2, marker="s", ms=6, label="Fails or stalls")
    a.set_xticks(range(len(k)), [f"${i}" for i in k])
    a.set_ylim(0, 100)
    a.legend(frameon=False, fontsize=8, labelcolor=INK)
    _axes(a, "Simulated evaluation: % of paths by risk per trade")
    fig.suptitle(f"{r['title']}: {r['status']}   (out of sample {r['oos_dates'][0]} to {r['oos_dates'][1]}, {r['oos']['trades']} trades)",
                 x=0.01, ha="left", fontsize=12, color=INK, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out, dpi=80)
    plt.close(fig)


def overview(results: list[dict[str, Any]], out: Path) -> None:
    rs = order(results)[::-1]
    fig, ax = plt.subplots(1, 2, figsize=(14, 8), sharey=True, facecolor="white")
    y = np.arange(len(rs))
    a = ax[0]
    for i, r in enumerate(rs):
        a.plot(r["oos"]["ci95"], [i, i], color=BLUE, lw=2, solid_capstyle="round")
    a.scatter([r["oos"]["mean_r"] for r in rs], y, color=BLUE, s=40, zorder=3, edgecolor="white")
    a.axvline(0, color=INK, lw=1)
    a.set_yticks(y, [r["title"] for r in rs], fontsize=8)
    _axes(a, "Average result per trade after costs (R), with 95% interval")
    a.grid(axis="x", color=GRID)
    a = ax[1]
    pas = [r["account"]["baseline"]["evaluation"]["p_pass"] * 100 for r in rs]
    ctl = [r["account"]["no_edge"]["evaluation"]["p_pass"] * 100 for r in rs]
    a.barh(y, pas, color=BLUE, height=0.6, label="Strategy")
    a.scatter(ctl, y, color=ORANGE, marker="D", s=36, zorder=3, label="Same trades with the edge removed")
    a.axvline(60, color=INK, lw=1, ls="--")
    a.text(59, len(rs) - 0.6, "required: 60%", ha="right", fontsize=8, color=MUTED)
    a.set_xlim(0, 65)
    a.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=INK)
    _axes(a, "Simulated chance of passing LucidPro 50K in 250 days (%)")
    a.grid(axis="x", color=GRID)
    fig.tight_layout()
    fig.savefig(out, dpi=90)
    plt.close(fig)


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.0f}%"


def table(results: list[dict[str, Any]]) -> str:
    head = ("| Strategy | Status | Trades | Net P&L, 1 MNQ | Profit factor | Max drawdown | OOS expectancy (95% CI) | Pass | Fail or stall | Gates cleared | Neighbours profitable |\n"
            "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|\n")
    out = []
    for r in order(results):
        m, e = r["oos"], r["account"]["baseline"]["evaluation"]
        out.append(
            f"| [{r['title']}](figures/{r['strategy']}.png) | {r['status']} | {m['trades']} | ${m['net_dollars_per_mnq']:,.0f} | {m['profit_factor']:.2f} "
            f"| {m['max_dd_r']:.0f}R | {m['mean_r']:+.3f}R ({m['ci95'][0]:+.2f} to {m['ci95'][1]:+.2f}) | {pct(e['p_pass'])} "
            f"| {pct(e['p_fail_effective'])} | {sum(g['ok'] for g in r['gates'])}/{len(r['gates'])} | {pct(r['robustness']['grid_positive_share'])} |")
    return head + "\n".join(out)


def build(R: Research) -> dict[str, Any]:
    res = R.latest()
    if not res:
        raise RuntimeError("no verdicts yet; run: atom8n research run")
    (REPORTS / "figures").mkdir(parents=True, exist_ok=True)
    for r in res:
        figure(R, r, REPORTS / "figures" / f"{r['strategy']}.png")
    overview(res, REPORTS / "figures" / "overview.png")
    winners = [r for r in res if r["status"] == "PASS"]
    dq = json.loads((REPORTS / "data_quality.json").read_text())
    counts = {s: sum(r["status"] == s for r in res) for s in ("PASS", "FAIL", "INSUFFICIENT_DATA", "UNVERIFIED")}
    opened = [r["strategy"] for r in res if r["holdout_opened"]]
    man: dict[str, Any] = {
        "built": now(), "commit": git_head(), "code": code_fingerprint(), "protocol": R.protocol_hash, "data": R.data_hash,
        "sim_version": SIM_VERSION, "seed": R.seed, "python": platform.python_version(),
        "packages": {p: version(p) for p in ("numpy", "polars", "scipy", "matplotlib")},
        "configs": {p.name: file_sha256(p)[:16] for p in sorted(CONFIG_DIR.glob("*.yaml"))},
        "trials_current": sum(t.get("sim_version") == SIM_VERSION for t in R.trials.rows), "trials_logged": len(R.trials.rows),
        "verdicts": counts, "holdout_opened": opened,
    }
    (REPORTS / "manifest.json").write_text(json.dumps(man, indent=1))
    lines = ["# Strategy comparison", "", "## " + ("Validated strategies" if winners else "NO VALIDATED STRATEGY"), ""]
    lines += [
        f"{len(res)} strategies, {man['trials_current']} configurations. " + ", ".join(f"{v} {k}" for k, v in counts.items()) + ".",
        "", "![Overview](figures/overview.png)", "", table(res), "",
        "**How to read this**", "",
        f"- Results are walk-forward out of sample, {res[0]['oos_dates'][0]} to {res[0]['oos_dates'][1]}. Settings for each year were chosen on the four years before it.",
        "- Prices are NQ, rescaled to an index level of 28,000. MNQ costs are a proxy because the archive holds no MNQ data.",
        "- R is one unit of planned risk (entry to stop). Net P&L is for one MNQ on every signal, with no account limits.",
        "- Pass and fail come from 4,000 simulated evaluations of up to 250 trading days. Paths that did neither are still open.",
        "- Rank order: gates cleared, then the low end of the expectancy interval.",
        f"- The {R.protocol['partitions']['holdout'][0]} to {R.protocol['partitions']['holdout'][1]} holdout was "
        + (f"opened for: {', '.join(opened)}." if opened else "never opened, because nothing earned it. It is still clean."),
        "", "## Why each one failed", "", "| Strategy | Gates missed |", "|---|---|",
        *[f"| {r['title']} | {'; '.join(r['reasons'])} |" for r in order(res)],
        "", "## Costs, timing and regimes", "",
        "| Strategy | Gross R | Baseline | Adverse | Severe | One bar late | Low vol | Mid vol | High vol | Long | Short | Extreme days |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    f = lambda v: "n/a" if v is None else f"{v:+.3f}"  # noqa: E731
    for r in order(res):
        m, g = r["oos"], r["regimes"]
        lines.append(f"| {r['title']} | {f(m['gross_mean_r'])} | {f(m['mean_r'])} | {f(m['adverse_mean_r'])} | {f(m['severe_mean_r'])} | "
                     f"{f(r['robustness']['one_bar_late_mean_r'])} | " + " | ".join(f(g[k]["mean_r"]) for k in ("low_vol", "mid_vol", "high_vol", "long", "short", "extreme_days")) + " |")
    lines += ["", "## Account simulation", "",
              "| Strategy | Risk per trade | One MNQ stop | Pass (95% CI) | No-edge control | Adverse costs | Median days to pass | Intraday DD p95 | Losing streak p95 | Funded: any payout | Funded: mean payout |",
              "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for r in order(res):
        A = r["account"]
        e, fu = A["baseline"]["evaluation"], A["baseline"]["funded"]
        md = e["days_to_pass"]["median"]
        lines.append(f"| {r['title']} | ${A['risk_dollars']} | ${2 * r['oos']['median_stop_points']:,.0f} | {pct(e['p_pass'])} ({pct(e['p_pass_ci'][0])} to {pct(e['p_pass_ci'][1])}) | "
                     f"{pct(A['no_edge']['evaluation']['p_pass'])} | {pct(A['adverse']['evaluation']['p_pass'])} | {'n/a' if md is None else round(md)} | ${e['dd_intraday_p95']:,.0f} | "
                     f"{e['losing_streak_p95']:.0f} | {pct(fu['p_any_payout'])} | ${fu['mean_trader_payout']:,.0f} |")
    lines += ["", "Confidence intervals cover simulation noise only. They do not cover the chance that the backtest itself is wrong. "
              "Simulated pass rates are not a forecast. Expected evaluation and reset cost is not shown because no official price was found.", "",
              f"Data: {dq['sessions']:,} sessions, {dq['tradable_sessions']:,} tradable. Commit `{man['commit'][:10]}`, protocol `{R.protocol_hash}`."]
    (REPORTS / "REPORT.md").write_text("\n".join(lines) + "\n")
    state(R, res, man)
    return man


def state(R: Research, res: list[dict[str, Any]], man: dict[str, Any]) -> None:
    done = {r["strategy"] for r in res}
    left = [s.name for s in LIBRARY if s.name not in done]
    ok = [r["strategy"] for r in res if r["status"] == "PASS"]
    near = order(res)[:4]
    txt = f"""# Research state

Generated by `atom8n report` at {man['built']}. Do not edit by hand.

## Where things stand

- Stage: {'complete for protocol v1' if not left else 'verdicts in progress'}. No process is running.
- Trials: {man['trials_current']} configurations under simulator version {SIM_VERSION}; {man['trials_logged']} ledger rows in all, superseded ones included.
- Verdicts: {', '.join(f'{v} {k}' for k, v in man['verdicts'].items())}.
- Passing candidates: {', '.join(ok) or 'none. NO VALIDATED STRATEGY. Live execution stays disabled.'}
- Holdout ({' to '.join(R.protocol['partitions']['holdout'])}): {'opened for ' + ', '.join(man['holdout_opened']) if man['holdout_opened'] else 'sealed, never opened'}.
- Remaining candidates: {', '.join(left) or 'none under protocol v1'}.

## Closest to passing

{chr(10).join(f"- {r['title']}: missed {'; '.join(r['reasons'])}" for r in near)}

Do not re-tune these on 2013-2022. That data has now been seen.

## Data limits

- One-minute OHLCV bars for NQ only. No MNQ, trades, quotes or order book.
- MNQ costs are assumed. A strategy traded in MNQ can reach UNVERIFIED at best until MNQ data is added.
- The order of prices inside a bar is unknown and is always resolved against the strategy.

## Failed experiments

All of them: `research/ledger.jsonl` (every configuration), `research/verdicts.jsonl` (every verdict), `reports/results/` (full detail).

## To verify before any live use

{chr(10).join(f'- `{k}`: {RuleSet.load().raw["rules"][k].get("note", "no official value found")}' for k in RuleSet.load().unverified())}

## Resume

```bash
atom8n ingest --archive /path/to/GLBX-20261220-GWAL7SGEEV.zip
atom8n research run      # skips finished work
atom8n report
```

## Next, if research continues

1. Buy MNQ `ohlcv-1m` and a sample of MNQ/NQ `mbp-1` quotes, to replace the assumed slippage.
2. Write protocol v2 before testing anything new: new candidates, new trial budget, and N carried forward from this ledger.
3. Keep the holdout for one candidate that clears every earlier gate.
"""
    (ROOT / "RESEARCH_STATE.md").write_text(txt)
