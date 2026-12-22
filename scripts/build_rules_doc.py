"""Write docs/RULES.md from configs/lucidpro50k.yaml."""

from pathlib import Path

from atom8n.rules import RuleSet

R = RuleSet.load().raw
out = ["# LucidPro 50K rules", "", f"Read from Lucid's help centre on {R['retrieved']}. Generated from `configs/lucidpro50k.yaml`. Rules change, so check again before you buy.", "",
       "**VERIFIED** means an official page states it. **UNVERIFIED** means the page is silent or contradicts another. The value shown is then our cautious assumption, and it blocks live trading.", "",
       "| Rule | Value | Status | Source | Note |", "|---|---|---|---|---|"]
for k, v in R["rules"].items():
    val = "none" if v["value"] is None else v["value"]
    out.append(f"| {k.replace('_', ' ')} | {val} | {v['status']} | [{v['source']}]({R['sources'][v['source']]}) | {v.get('note', '')} |")
out += ["", "## How the drawdown works", "",
        "- The floor starts at $48,000. After each session it moves to the highest closing balance minus $2,000. It never falls.",
        "- Once a close reaches $52,100 the floor locks at $50,100.", "- Open profit never moves the floor.",
        "- We assume an open loss that touches the floor ends the account. Lucid does not say.", "",
        "## Evaluation and funded stage", "", "| | Evaluation | Funded |", "|---|---|---|",
        "| Goal | $3,000 profit | Payouts |", "| Drawdown and size limits | Same | Same |",
        "| Consistency | None | Best day at most 40% of cycle profit |", "| Payout | n/a | Balance of $52,600 or more, $500 cycle profit, 90% to you |", "",
        "## Prohibited", "", "- High-frequency trading. No numeric threshold is given.",
        "- Microscalping: over half of profit from trades held five seconds or less.",
        "- Hedging across accounts, users or firms, including NQ against ES.",
        "- Exploiting simulated fills, system errors or delays ([source](" + R["sources"]["integrity"] + ")).", "",
        "## Ask Lucid before going live", ""]
out += [f"- **{k.replace('_', ' ')}.** {R['rules'][k].get('note', 'No official figure found.')}" for k in RuleSet.load().unverified()]
(Path(__file__).resolve().parents[1] / "docs" / "RULES.md").write_text("\n".join(out) + "\n")
