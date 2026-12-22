"""Write research/results/EXP-507.md from the saved result and the saved multi-horizon figures. Calculates nothing new."""

import json

from atom8n.config import ROOT

R = json.loads((ROOT / "research/results/EXP-507.json").read_text())
M = json.loads((ROOT / "research/vault/population.json").read_text())["candidates"]["multi_horizon"]
SE = json.loads((ROOT / "research/results/EXP-300.json").read_text())["paths"]["multi_horizon"]
assert all(R["accounts"][p]["rules"] == M["accounts"][p]["rules"] for p in ("pro", "direct"))
pc, usd = (lambda x: f"{100 * x:.1f}%"), (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}")
to = lambda x, f: f"{f(x[0])} to {f(x[1])}"  # noqa: E731
sim = lambda v, se, f: to([v - 1.645 * se, v + 1.645 * se], f)  # noqa: E731
bino = lambda p: (p * (1 - p) / 4000) ** 0.5  # noqa: E731
L = ["# EXP-507: payout simulation for moving averages 8/55", "", f"**{R['label'].capitalize()}.** All dollars are simulated. It decides nothing: SAFETY, rankings and eligibility are unchanged.", "",
     f"- **Input:** {R['trades']} saved trades on {R['trade_days']} of {R['scored_days']:,} days, 2017-2022. One MNQ.", f"- **Specification:** [EXP-507.yaml](../experiments/EXP-507.yaml), pushed first as `{R['spec_commit'][:7]}`. It holds every hash, cost, count and seed.",
     f"- **Trials counted:** {R['trials_counted']}, this look included.", "",
     "Two kinds of error are shown. **History range** is how far the figure could move with a different run of trades, and is the one that matters. **Simulation range** only reflects using 4,000 accounts. Both are 90% ranges.", ""]
for p, n in (("pro", "LucidPro 50K"), ("direct", "LucidDirect 50K")):
    a, e = R["accounts"][p], R["accounts"][p]["sim_error"]
    L += [f"## {n}", "", "| | Result | History range | Simulation range |", "|---|--:|--:|--:|"]
    if a["p_pass"] is not None:
        L.append(f"| Passes the evaluation | {pc(a['p_pass'])} | {to(a['p_pass_90'], pc)} | {sim(a['p_pass'], e['p_pass_se'], pc)} |")
    L += [f"| Reaches a payout | {pc(a['p_payout'])} | {to(a['p_payout_90'], pc)} | {sim(a['p_payout'], e['p_payout_se'], pc)} |", f"| Account lost before a payout | {pc(a['p_lost'])} | {to(a['p_lost_90'], pc)} | {sim(a['p_lost'], e['p_lost_se'], pc)} |",
          f"| Average net per attempt, failures and fees included | {usd(a['net'])} | {to(a['net_90'], usd)} | {sim(a['net'], e['net_se'], usd)} |", f"| Average worst drawdown | {usd(a['drawdown_mean'])} | {to(a['drawdown_mean_90'], usd)} | {sim(a['drawdown_mean'], e['drawdown_mean_se'], usd)} |",
          "", f"Drawdown across accounts: median {usd(a['drawdown']['median'])}, 95th percentile {usd(a['drawdown']['p95'])}. Median time to a payout: {a['days_to_payout']['median']:.0f} trading days.", ""]
L += ["## Against multi-horizon", "", "Same days, costs, account rules, seed, 4,000 accounts and method. Multi-horizon's figures were already saved and were not simulated again.", "", "| | MA 8/55, Pro | Multi-horizon, Pro | MA 8/55, Direct | Multi-horizon, Direct |", "|---|--:|--:|--:|--:|"]
C = [R["accounts"]["pro"], M["accounts"]["pro"], R["accounts"]["direct"], M["accounts"]["direct"]]
line = lambda n, f: f"| {n} | " + " | ".join(f(x) for x in C) + " |"  # noqa: E731
L += [line("Passes the evaluation", lambda x: "n/a" if x["p_pass"] is None else pc(x["p_pass"])), line("Reaches a payout", lambda x: pc(x["p_payout"])), line("History range", lambda x: to(x["p_payout_90"], pc)), line("Account lost before a payout", lambda x: pc(x["p_lost"])),
      line("Net per attempt", lambda x: usd(x["net"])), line("History range", lambda x: to(x["net_90"], usd)), line("Net at higher costs", lambda x: usd(x["net_adverse"])), line("Net at half the edge", lambda x: usd(x["net_half_edge"])), line("Net with no edge", lambda x: usd(x["net_no_edge"])),
      line("Drawdown, median", lambda x: usd(x["drawdown"]["median"])), line("Drawdown, 95th percentile", lambda x: usd(x["drawdown"]["p95"])), "",
      f"Multi-horizon's simulation range is {sim(M['accounts']['pro']['net'], SE['pro | 1 MNQ']['baseline']['expected_net_se'], usd)} on Pro and {sim(M['accounts']['direct']['net'], SE['direct | 1 MNQ']['baseline']['expected_net_se'], usd)} on Direct.", "",
      "**8/55 has better pass, payout, loss and net figures on both accounts, but the history ranges overlap widely.** Its median wait for a payout on Pro is longer: 234 trading days against 203.", "", "No gate was applied. On Pro the payout rate is 59.95% before rounding.", "", "## Why this flatters 8/55", "",
      "- It was picked on 2019-2022, four of the six years simulated here. Those years earned +0.179R a trade. The two years not used to pick it earned +0.024R.", "- It has the highest 2017-2022 total of its eight settings.", "- Multi-horizon was the rule's choice before every scored year, so it carries less of this bias.", "",
      "The history ranges do not correct for any of this.", "", "## Missing comparable results", "", "- **For multi-horizon:** history ranges for the pass rate, account-loss rate and average drawdown. They were not saved.", "- **For the difference:** no paired test of 8/55 against multi-horizon exists, so I cannot say how likely the gap is to be real.",
      "- **For 8/55:** deflated Sharpe, family-wise and random-direction tests of this setting alone.", "- **For both:** any result on data that did not shape them.", ""]
(ROOT / "research/results/EXP-507.md").write_text("\n".join(L))
