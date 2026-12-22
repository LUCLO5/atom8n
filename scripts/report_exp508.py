"""Write research/results/EXP-508.md from saved results. Calculates nothing new."""

import json

from atom8n.config import ROOT

R = json.loads((ROOT / "research/results/EXP-508.json").read_text())
S3 = json.loads((ROOT / "reports/slot3_comparison.json").read_text())["trim"]["MA 8/55"]
P, D = R["gates"]["pro"], R["gates"]["direct"]
usd, dec, pct = (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}"), (lambda x: f"{x:.3f}"), (lambda x: f"{100 * x:.2f}%".replace(".00%", "%"))
R3 = lambda x: f"{x:+.3f}R"  # noqa: E731
STAT = [  # label, criterion, format, method, code
    ("Average trade, low end of 95% range", "above 0", R3, "2,000 resamples of the days in five-day blocks", "`validation.metrics`"),
    ("Profit factor", "at least 1.10", dec, "Gross wins over gross losses, after costs", "`validation.metrics`"),
    ("Average trade at higher costs", "above 0", R3, "Same trades, adverse costs", "`validation.metrics`"),
    ("Deflated Sharpe probability", "at least 0.95", dec, "Corrects for the best of 440 trials", "`Lab.deflated`, `stats.deflated_sharpe`"),
    ("Family-wise SPA p-value", "at most 0.10", lambda x: f"{x:.4f}", "Compared with every stored strategy and setting", "`Lab.spa`, `stats.spa_test`"),
    ("Share of positive years", "at least 0.60", dec, "Five of six years", "`validation.regimes`"),
    ("Worst market regime, average trade", "above -0.10R", R3, "The worst was low volatility", "`validation.regimes`"),
    ("Share of the grid that is profitable", "at least 0.60", dec, "All eight settings, read from the round 1 file", "`reports/results/ma_trend.json`"),
    ("Random-direction p-value", "at most 0.05", dec, "Same entries, coin-flip direction, 200 times", "`Lab.random_direction`"),
    ("Average trade without the best 5%", "above 0", R3, "38 of 756 trades removed", "`vault.measure.measure`"),
]
PAY = [("Reaches a payout", "at least 60%", pct), ("Account lost before a payout", "at most 35%", pct), ("Reaches a payout at higher costs", "at least 50%", pct), ("Payout rate above the no-edge control", "at least 10 points", pct),
       ("Net per attempt at half the edge", "above $0", usd), ("Net per attempt, low end of 90% range", "above $0", usd)]
v = lambda x: "met" if x["ok"] else "**FAIL**"  # noqa: E731
L = ["# EXP-508: champion gates for SAFETY slot 4", "", f"**Selection-affected evaluation on previously used data. Not independent validation, and not a champion promotion.** Moving averages 8/55, one MNQ, exactly as locked (`{R['snapshot_sha256'][:16]}`).", "", "## Result", "",
     f"**Not eligible to be a champion on either account.** It misses {sum(not x['ok'] for x in D)} of {len(D)} gates on LucidDirect and {sum(not x['ok'] for x in P)} of {len(P)} on LucidPro. Every gate could be calculated; none is left as not evaluated.", "",
     "**\"Met\" means only that a number cleared its threshold.** The rules ask for walk-forward trades, where each year uses a setting chosen beforehand. A fixed 8/55 has none, so no gate here is met out of sample.", "",
     "## Trading gates, same for both accounts", "", "Window: 2017-01-03 to 2022-12-30, 756 trades.", "", "| Gate | Needs | Result | Verdict | Method | Code |", "|---|---|--:|---|---|---|",
     *[f"| {n} | {c} | {f(x['value'])} | {v(x)} | {m} | {k} |" for (n, c, f, m, k), x in zip(STAT, P)], "",
     "## Payout gates", "", "Read from [EXP-507](EXP-507.md): 4,000 simulated accounts resampled from the same window. Nothing was simulated again.", "", "| Gate | Needs | LucidPro | Verdict | LucidDirect | Verdict |", "|---|---|--:|---|--:|---|",
     *[f"| {n} | {c} | {f(a['value'])} | {v(a)} | {f(b['value'])} | {v(b)} |" for (n, c, f), a, b in zip(PAY, P[10:], D[10:])], "",
     "Thresholds come from `configs/protocol_v3.yaml`, and the last one from `configs/vault.yaml`. `vault.lab.gates` applied them unchanged. The rules require at least 200 trades before any gate is judged; there are 756.", "",
     "## Reading the main ones", "", "- **Deflated Sharpe, the main luck test, fails clearly.** Its Sharpe ratio of 1.41 is unremarkable for the best of 440 trials.",
     "- **SPA is met, narrowly.** The two tests ask different questions and the rules require both. Its standard error is about 0.006 and the gap to the limit is 0.0115, so another random seed could land closer to the line.", "- **The concentration warning is a defined gate, and it fails.** The rule is an average trade above zero without the best 5% of trades.",
     "- **On LucidPro, two payout gates miss by a hair:** 59.95% against 60%, and 48.88% against 50%. A miss is a miss.", "- **On LucidDirect, every payout gate is met.** The two misses are trading gates.", "",
     "## The two windows", "", "| Period | Role | Average trade |", "|---|---|--:|", f"| 2019-2022 | **Used to select 8/55.** In-sample | {R3(S3['2019-2022']['mean_r'])} |", f"| 2017-2018 | Historical evaluation data, **not independent** | {R3(S3['2017-2018']['mean_r'])} |",
     f"| 2017-2022 | What the gates score | {R3(S3['2017-2022']['mean_r'])} |", "", "**2017-2018 is not out of sample.** The final pick did not use it, but earlier research did:", "",
     "- It is registered as development data in `research/vault/events.jsonl`.", "- 8/55's own 2013-2018 result was logged in round 1, before slot 4 was considered.", "- The 98 exploratory looks covered 2013-2018.", "- It helped choose this family's settings for 2019 to 2022, and the family was kept after seeing 2017-2022.", "",
     "In its favour, the eight settings were fixed in commit `a660b85`, before any real-data result.", "", "The volatility cut-offs in the regime gate come from 2013-2018, as the method prescribes.", "",
     "## Trial count: unchanged at 440", "", "- **Written rule:** `vault.trials.count` counts distinct settings in the ledger plus 98 looks. Only running a setting writes to the ledger. Judging has never added a trial, in any round.", "- **Applied here:** 8/55 is already counted, so this adds none.",
     "- **Ambiguity for the owner:** EXP-507 counted its payout look as one more trial. That was a stricter choice made for that experiment, not the written rule. Following it here would make 441.", "- **Effect:** a higher count can only lower the deflated Sharpe probability, and SPA does not use the count. No verdict would change.", "",
     "## Checks", "", f"- {R['control']}, so the luck tests ran as they did for slots 1 to 3.", f"- Registered first as [EXP-508.yaml](../experiments/EXP-508.yaml), commit `{R['spec_commit'][:7]}`.", "- The holdout and EXP-401 were not touched. No setting was picked and no payout simulated.", "",
     "## What is still missing", "", "- Any test on data that did not shape 8/55.", "- A walk-forward record for this fixed setting. It cannot exist on data already used to pick it.", ""]
(ROOT / "research/results/EXP-508.md").write_text("\n".join(L))
