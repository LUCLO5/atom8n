"""Write the round 3 report, one page per experiment, and RESEARCH_STATE.md from saved results."""

import json
import subprocess
from collections import Counter
from statistics import NormalDist

import yaml

from atom8n import holdout
from atom8n.config import ROOT
from atom8n.experiments import RESULTS, SPECS
from atom8n.rules import RuleSet
from atom8n.strategies import LIBRARIES, LIBRARY3
from atom8n.vault.store import Events
from atom8n.vault.trials import count as counted

BRANCH = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
load = lambda e: json.loads((RESULTS / f"{e}.json").read_text())  # noqa: E731
spec = lambda e: yaml.safe_load((SPECS / f"{e}.yaml").read_text())  # noqa: E731
pc = lambda x: f"{100 * x:.0f}%"  # noqa: E731
usd = lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}"  # noqa: E731
E = [f"EXP-{i}" for i in (*range(301, 312), 313)]
R = {e: load(e) for e in E}
B0, BOOK = load("EXP-300"), load("EXP-312")
TITLES = {s.name: s.title for v in LIBRARIES.values() for s in v}
BATCH = {"A": E[:6], "B": E[6:11], "C": ["EXP-312", "EXP-313"]}


def path_table(p: dict) -> list[str]:  # type: ignore[type-arg]
    out = ["| Account and size | Paid | Lost first | Paid, adverse costs | Paid, half the edge | Paid, no edge | Median days | Net cash | Net cash, half the edge |",
           "|---|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for k, x in p.items():
        b = x["baseline"]
        md = b["days_to_payout"]["median"]
        out.append(f"| {k.replace('direct', 'LucidDirect').replace('pro', 'LucidPro').replace(' |', ',')} | {pc(b['p_payout'])} | {pc(b['p_fail_before_payout'])} | {pc(x['adverse']['p_payout'])} | "
                   f"{pc(x['half_edge']['p_payout'])} | {pc(x['no_edge']['p_payout'])} | {'n/a' if md is None else round(md)} | {usd(b['expected_net'])} | {usd(x['half_edge']['expected_net'])} |")
    return out


for e, r in R.items():
    s, m = spec(e), r["oos"]
    L = [f"# {e}: {r['title']}", "", f"**{r['status']}.** Eligible for a blind test: no.", "", f"- **Hypothesis:** {s['hypothesis']}", f"- **Why now:** {s['why_now']}",
         f"- **Entry:** {s['entry']}", f"- **Exit:** {s['exit']}", f"- **Settings tried:** {r['configs_tried']}, `{json.dumps(s['parameters'])}`",
         f"- **Data used:** 2013-01-03 to 2022-12-30. Scored on {r['oos_dates'][0]} to {r['oos_dates'][1]}. Holdout sealed.",
         f"- **Specification:** [{e}.yaml](../experiments/{e}.yaml), commit `{r['spec_commit'][:7]}`. Run at `{r['run_commit'][:7]}`. {r['trials_counted']} trials counted.", ""]
    if m["trades"]:
        L += ["| Trades | Expectancy (95% CI) | Profit factor | Annual Sharpe | Max drawdown | Win rate |", "|--:|--:|--:|--:|--:|--:|",
              f"| {m['trades']} | {m['mean_r']:+.3f}R ({m['ci95'][0]:+.2f} to {m['ci95'][1]:+.2f}) | {m['profit_factor']:.2f} | {m['sharpe_daily']:.2f} | {m['max_dd_r']:.0f}R | {pc(m['win_rate'])} |", ""]
    if r["gates"]:
        L += ["| Gate | Result | Limit | Met |", "|---|--:|--:|---|", *[f"| {g['name'].replace(' | ', ', ')} | {g['value']:.3f} | {g['limit']:g} | {'yes' if g['ok'] else '**no**'} |" for g in r["gates"]], ""]
    else:
        L += ["**Not judged:** " + "; ".join(r["reasons"]) + ".", ""]
    if r.get("payout"):
        L += ["## Being paid", "", *path_table(r["payout"]), "", "Net cash is the average per account over up to five payouts, after Lucid's 10% and the undiscounted price. Paths run up to 750 trading days.", ""]
    (RESULTS / f"{e}.md").write_text("\n".join(L))

bk = BOOK["results"]
(RESULTS / "EXP-312.md").write_text("\n".join([
    "# EXP-312: yearly book of the best strategies", "", "**FAIL.** Eligible for a blind test: no.", "", "- **Question:** " + spec("EXP-312")["hypothesis"], "- **Rule:** " + spec("EXP-312")["rules"],
    f"- **Specification:** [EXP-312.yaml](../experiments/EXP-312.yaml), commit `{BOOK['spec_commit'][:7]}`. {BOOK['trials_counted']} trials counted. Holdout sealed.", "",
    "| Strategies held | Annual Sharpe | Deflated Sharpe probability | Expectancy | Profitable years |", "|--:|--:|--:|--:|--:|",
    *[f"| {k} | {v['sharpe']:.2f} | {v['deflated_sharpe']:.3f} | {v['oos']['mean_r']:+.3f}R | {sum(x > 0 for x in v['years'].values())}/6 |" for k, v in bk.items()], "",
    "Adding strategies made it worse. The best performers are versions of one bet, intraday trend, so they do not diversify each other.", ""]))

sh = B0["annual_sharpe"]
top = {}
for prod in ("direct", "pro"):
    top[prod] = sorted(((max((x for x in p if x.startswith(prod)), key=lambda x: p[x]["baseline"]["p_payout"]), n) for n, p in B0["paths"].items()),
                       key=lambda z: -B0["paths"][z[1]][z[0]]["baseline"]["p_payout"])[:4]
(RESULTS / "EXP-300.md").write_text("\n".join([
    "# EXP-300: who gets paid under Lucid's own rules", "", "Account analysis of the 69 earlier strategies. No new settings. It cannot make anything eligible.", "",
    f"Specification: [EXP-300.yaml](../experiments/EXP-300.yaml), commit `{B0['spec_commit'][:7]}`. Holdout sealed.", "",
    *[z for prod, nm in (("direct", "LucidDirect"), ("pro", "LucidPro")) for z in (
        f"## Best on {nm}", "", "| Strategy | Size | Paid | Lost first | Half the edge | No edge | Net cash | Net cash, half the edge |", "|---|---|--:|--:|--:|--:|--:|--:|",
        *[f"| {TITLES[n]} | {k.split('| ')[1]} | {pc(B0['paths'][n][k]['baseline']['p_payout'])} | {pc(B0['paths'][n][k]['baseline']['p_fail_before_payout'])} | {pc(B0['paths'][n][k]['half_edge']['p_payout'])} | "
          f"{pc(B0['paths'][n][k]['no_edge']['p_payout'])} | {usd(B0['paths'][n][k]['baseline']['expected_net'])} | {usd(B0['paths'][n][k]['half_edge']['expected_net'])} |" for k, n in top[prod]], "")],
    "These are the best of 69, picked after the fact, so the baseline columns are flattering. The half-edge columns are a fairer guide.", "",
    "## How much edge is needed", "", "Trend committee, one MNQ, with its measured edge scaled:", "", "| Share of the edge | Paid on Direct | Paid on Pro |", "|--:|--:|--:|",
    *[f"| {pc(float(k))} | {pc(v['direct | 1 MNQ'])} | {pc(v['pro | 1 MNQ'])} |" for k, v in B0["edge_multiple_trend_vote"].items()], "",
    "## The evidence bar", "", "| | Annual Sharpe |", "|---|--:|", f"| Trend committee | {sh['trend_vote']:.2f} |", f"| Best expected from luck, if all {B0['trials_counted']} trials were noise | {sh['expected_best_if_all_trials_were_noise']:.2f} |",
    f"| Best expected, given how spread out the trials are | {sh['expected_best_of_all_trials']:.2f} |", f"| Needed to pass the deflated Sharpe gate | {sh['needed_to_clear_deflated_sharpe']:.2f} |", ""]))

n_cfg = sum(len(s.configs()) for s in LIBRARY3) + 3
strategies = sum(len(v) for v in LIBRARIES.values()) + 1
configs = sum(len(s.configs()) for v in LIBRARIES.values() for s in v) + 3
trials = max(r["trials_counted"] for r in R.values())
trials = max(trials, configs + 98)
lead = R["EXP-309"]
lp, lm = lead["payout"], lead["oos"]
tv = B0["paths"]["trend_vote"]
stage = lambda ids, k: sum(bool((R[e] if e in R else {"stages": {}}).get("stages", {}).get(k)) for e in ids)  # noqa: E731
z = NormalDist().cdf
power = lambda sr, yrs, keep=1.0: z(sr * keep * yrs**0.5 - 1.645)  # noqa: E731
S = lm["sharpe_daily"]
commits = {b: (R.get(ids[-1]) or BOOK)["spec_commit"][:7] for b, ids in BATCH.items()}
L = ["# Round 3: getting paid under Lucid's own rules", "", "## Outcome", "",
     f"**No strategy is eligible for a blind test.** {len(LIBRARY3) + 1} new hypotheses, {n_cfg} settings. In total: {strategies} strategies and {configs} settings, with {trials} trials counted. The 2023-2026 holdout is still sealed.", "",
     "I stopped this direction with 12 of 60 settings unspent. The evidence says more rules on these same bars will not produce a credible winner.", "",
     "## LucidDirect or LucidPro?", "", "**Direct pays more often. Pro gives more for the money.** Same strategy, one MNQ per trade:", "",
     "| | Direct: paid | Direct: net cash | Pro: paid | Pro: net cash |", "|---|--:|--:|--:|--:|"]
for nm, p in (("Trend committee", tv), ("Trend committee, winners capped at 2R", lp)):
    for sc, lab in (("baseline", "as measured"), ("half_edge", "half the edge"), ("no_edge", "no edge")):
        d, q = p["direct | 1 MNQ"][sc], p["pro | 1 MNQ"][sc]
        L.append(f"| {nm}, {lab} | {pc(d['p_payout'])} | {usd(d['expected_net'])} | {pc(q['p_payout'])} | {usd(q['expected_net'])} |")
d1, p1 = lp["direct | 1 MNQ"]["baseline"], lp["pro | 1 MNQ"]["baseline"]
L += ["", "- Direct skips one $3,000 hurdle, which matters more than its 20% rule when trades are small.", "- Pro costs $180 against $515, so a failed attempt hurts less.",
      f"- For the capped version, the fees spent before a first payout average {usd(d1['expected_fees_to_first_payout'])} on Direct and {usd(p1['expected_fees_to_first_payout'])} on Pro, counting repeat attempts.",
      f"- Median time to a first payout is {d1['days_to_payout']['median']:.0f} trading days on Direct and {p1['days_to_payout']['median']:.0f} on Pro.", f"- On Direct, the 20% rule delays a payout in {pc(d1['p_consistency_delay'])} of accounts.",
      "- Two or three MNQ cut the odds on both. One contract is already large for a $2,000 drawdown.", "", "Prices are undiscounted and come from reviewers, not from a Lucid page I could read. Details: [rules audit](../docs/RULES_AUDIT.md).", "",
      "## What each batch showed", "", "| Batch | Hypotheses | Settings | Single-strategy tests | Luck tests | Payout gates |", "|---|--:|--:|--:|--:|--:|"]
for b, ids in BATCH.items():
    n = sum(R[e]["configs_tried"] if e in R else 3 for e in ids)
    L.append(f"| {b} (registered `{commits[b]}`) | {len(ids)} | {n} | {stage(ids, 'single_strategy')} | {stage(ids, 'multiple_testing')} | {stage(ids, 'payout')} |")
L += ["", "**A. Overnight and pre-market.** Small gross gains, eaten by costs. Fading quiet Asian hours lost the most, so fading is closed as a direction. "
      "The 7:00 CT committee made nothing. I had written beforehand that this would weaken the 9:30 result, and it does.", "",
      "**B. Combining signals and capping winners.** A vote of all 38 continuation rules made money but was no stronger than its best member. "
      f"Capping the trend committee at 2R worked as intended: {lm['mean_r']:+.2f}R per trade, and {lead['robustness']['mean_r_without_best_5pct']:+.2f}R without its best 5% of trades.", "",
      f"**C. The ceiling.** Each year's best 3, 6 or 12 strategies, chosen on past data only, reached a Sharpe ratio of {max(v['sharpe'] for v in bk.values()):.2f}. The gate needs about {sh['needed_to_clear_deflated_sharpe']:.1f}. "
      "The good strategies are all the same bet, so stacking them does not help. The turn-of-month effect did not show up in NQ cash hours.", "",
      "## Best candidate: trend committee, winners capped at 2R", "",
      "At 9:30 CT, trade only if price is on the same side of the cash open, VWAP, prior close, 26-bar average and 20-day average. Stop 0.25 ATR, target 2R, exit 14:59 CT.", "",
      f"- **Good:** profitable in all six years, on all three targets, and without its best 5% of trades. {pc(d1['p_payout'])} paid on Direct.",
      f"- **Missed:** {'; '.join(x.replace(' | ', ', ') for x in lead['reasons'])}.",
      "- **Caution:** it is a variation on an idea found on this same data, and I chose to cap winners after seeing how much the big ones mattered. The payout odds inherit that flattery.", "",
      "## Every experiment", "", "| Experiment | Strategy | Status | Trades | Expectancy (95% CI) | Sharpe | Best account | Paid | Lost first | Main reason |", "|---|---|---|--:|--:|--:|---|--:|--:|---|"]
for e in [*E[:11], "EXP-312", "EXP-313"]:
    if e == "EXP-312":
        v = max(bk.values(), key=lambda x: x["sharpe"])
        L.append(f"| [EXP-312](../research/results/EXP-312.md) | Yearly book of the best strategies | FAIL | {v['oos']['trades']} | {v['oos']['mean_r']:+.3f} ({v['oos']['ci95'][0]:+.2f} to {v['oos']['ci95'][1]:+.2f}) | {v['sharpe']:.2f} | n/a | n/a | n/a | {BOOK['reasons'][0]} |")
        continue
    r = R[e]
    m, k = r["oos"], r["best_path"]
    b = r["payout"][k]["baseline"]
    L.append(f"| [{e}](../research/results/{e}.md) | {r['title']} | {r['status']} | {m['trades']} | {m['mean_r']:+.3f} ({m['ci95'][0]:+.2f} to {m['ci95'][1]:+.2f}) | {m['sharpe_daily']:.2f} | {k.replace('direct |', 'Direct,').replace('pro |', 'Pro,')} | {pc(b['p_payout'])} | {pc(b['p_fail_before_payout'])} | {r['reasons'][0]} |")
L += ["", "Baseline payout odds for all 69 earlier strategies: [EXP-300](../research/results/EXP-300.md).", "", "## Why stop here", "",
      f"The luck penalty grows with every trial and never resets. After {trials} trials on six scored years, a strategy needs a Sharpe ratio near {sh['needed_to_clear_deflated_sharpe']:.1f}. The best of {strategies} reached {sh['trend_vote']:.1f}. "
      "More variations raise the bar without adding information. Fresh data does the opposite: one frozen rule tested once on unseen days carries no such penalty.", "",
      "**This was my judgement, not a clean trigger.** The written rule was to stop after two batches with nothing \"inside half of the deflated-Sharpe hurdle\", and I worded it loosely. "
      f"If the hurdle is the {sh['needed_to_clear_deflated_sharpe']:.2f} needed to pass, half is {sh['needed_to_clear_deflated_sharpe'] / 2:.3f}. Batch B's best was {S:.3f}, so I should have stopped before batch C. "
      f"If it is the {sh['expected_best_of_all_trials']:.2f} expected from the best trial, the rule never triggered. Batch C added 7 settings to the count and changed no verdict.", "",
      "## Next test, frozen and waiting", "", "[EXP-401](../research/experiments/EXP-401.yaml): the capped trend committee, exactly as it stands, once, on NQ bars from June 2010 to December 2012. It needs data we do not have.", "",
      "| If the true edge is | Chance of passing on 2010-2012 | Chance of passing on the 2023-2026 holdout |", "|---|--:|--:|",
      *[f"| {n} | {pc(power(S, 2.55, k))} | {pc(power(S, 3.95, k))} |" for n, k in (("As measured", 1), ("Half", 0.5), ("Zero", 0))], "",
      "So a pass would mean something, and a fail would not fully rule the idea out.", "",
      "**Data to buy, if you choose to:** Databento `GLBX.MDP3`, `ohlcv-1m`, `NQ.FUT` (parent), 2010-06-06 to 2012-12-31. By size it is about a sixth of your first order. I have not requested a quote. Databento shows the exact price before you pay.", "",
      "## Integrity", "", "- Every specification was on GitHub before its run. The runner refuses otherwise.", "- The research data file no longer contains 2023-2026. [Holdout log](../research/holdout_log.jsonl).",
      "- Both simulators agree on every round 3 trade checked on real data.", "- 2017-2022 has now been scored three times. Treat every number here as optimistic.",
      "- EXP-312 books simultaneous trades one after another, which flatters its payout figures. Its verdict rests on the Sharpe ratio.",
      "- EXP-313's stated reason, month-end flows, is disputed by the paper it cites. The rule was tested as registered.", ""]
(ROOT / "reports" / "ROUND_3.md").write_text("\n".join(L))

led = [json.loads(x) for x in (ROOT / "research" / "ledger.jsonl").read_text().splitlines()]
unv = {n: RuleSet.load(f).unverified() for n, f in (("LucidPro", "lucidpro50k.yaml"), ("LucidDirect", "luciddirect50k.yaml"))}
(ROOT / "RESEARCH_STATE.md").write_text("\n".join([
    "# Research state", "", "Generated by `scripts/build_round3.py`. Do not edit by hand.", "", "## Where things stand", "",
    "- **NO VALIDATED STRATEGY. Nothing is eligible for a blind test.** Live trading is disabled.", "- Rounds 1 to 3 are complete. The research vault is built. ROUND-004 is registered and **has not been run**. No process is running.",
    "- Current view: [dashboard](DASHBOARD.md). Protected strategies: [SAFETY](SAFETY/README.md). Operation: [the vault](docs/VAULT.md).",
    f"- {strategies} strategies, {configs} settings, {counted(Events())} trials counted. The count never resets.", f"- Holdout 2023-01-01 to 2026-12-18: **{'USED' if holdout.consumed() else 'sealed'}**. It is not in the research data file.",
    "- New rules on the 2013-2022 NQ bars: I closed this direction after [round 3](reports/ROUND_3.md). The owner has since asked for bounded rounds that change the protected strategies one step at a time. The odds of a champion are poor for the same reason: the data is worn out.", "", "## Next action", "",
    "Run [EXP-401](research/experiments/EXP-401.yaml), already frozen, once NQ bars for June 2010 to December 2012 are available. That needs the owner to buy the data.", "",
    "Without it, two other routes add information: paper-trade the frozen rule forward, or have the owner approve spending the holdout. EXP-401's rule does not qualify for the holdout under the protocol.", "",
    "## Records", "", "| | |", "|---|---|", "| [Vault events](research/vault/events.jsonl) | Hash-chained: datasets, trial counts, rankings, champions |", "| [Trend Committee versions](research/prospective/TREND_COMMITTEE.md) | Every version, none chosen |", "| [Round 3](reports/ROUND_3.md) | Payout odds, batches, best candidate |", "| [Experiments](research/experiments) and [results](research/results) | One specification and one result each |",
    "| [Blind-testing protocol](docs/BLIND_TESTING_PROTOCOL.md) | Periods, seal, bar for a blind test |", "| [Leakage audit](docs/LEAKAGE_AUDIT.md) | Ten risks and what guards each |", "| [Rules audit](docs/RULES_AUDIT.md) | Official rules, assumptions, our preferences |",
    f"| [Ledger](research/ledger.jsonl) | {len(led)} rows, superseded ones included |", "| [Verdicts](research/verdicts.jsonl) | Append-only |", "| [Holdout log](research/holdout_log.jsonl) | What has been seen, and any use |",
    "| [Round 2](reports/NEW_STRATEGY_RESEARCH.md), [round 1](reports/REPORT.md) | Earlier rounds |", "", "## To verify with Lucid before any live use", "",
    *[f"- {n}: {', '.join(f'`{k}`' for k in v)}" for n, v in unv.items()], "", "## Resume", "", "```bash", "atom8n ingest --archive /path/to/GLBX-20261220-GWAL7SGEEV.zip   # drops 2023 onward",
    "atom8n research run --protocol 1 --jobs 2 && atom8n research run --protocol 2 --jobs 2", "python scripts/crosscheck_real.py 3", "python scripts/build_round3.py", "atom8n vault verify --data", "```", "",
    "To test a change to an existing strategy, use [the vault](docs/VAULT.md).", ""]))
print(Counter(r["status"] for r in R.values()), strategies, configs, trials, round(S, 2))
