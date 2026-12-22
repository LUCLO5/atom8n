"""Write ROUND-004's challengers and plan. Registration only: nothing is run."""

import yaml

from atom8n.config import ROOT, load_yaml
from atom8n.vault import lineage
from atom8n.vault.round import Vault

v = Vault()
cfg = load_yaml("vault.yaml")
A, B, C = "safety:trend_committee_original", "safety:trend_committee_capped_2r", "safety:multi_horizon_original"
SEED = 20261223
W = [
    ("trend_committee_child_001", A, {"vol_max": [0.8, 0.9]}, "On the most volatile days the stop is widest, so one loss uses up a large part of the $2,000 limit. Skipping those days should save more accounts than it costs in profit.",
     "Fewer accounts lost before a payout; profit per trade about unchanged.", "Skip days in the top 20% or 10% of the past year's volatility."),
    ("trend_committee_child_002", A, {"target_r": [3.0, 4.0]}, "Ten trades made 47% of the profit. A distant target should even out results while keeping most of the large wins that the 2R cap gives up.",
     "Less reliance on a few trades, with net between the original and the 2R version.", "Add a profit target at 3 or 4 times the risk."),
    ("trend_committee_capped_child_001", B, {"stop_scale": [0.75]}, "A smaller stop means smaller dollar losses with one contract, which cannot be cut in half.",
     "Smaller account drawdowns; a lower win rate.", "Cut the stop distance to 75%. The 2R target is rebuilt from the new stop.", ),
    ("trend_committee_capped_child_002", B, {"with_trend": [50]}, "The entry already uses a 20-day average. If trend is the source of the edge, agreeing with a slower trend should help.",
     "Fewer, better trades.", "Trade only with the 50-day trend."),
    ("multi_horizon_child_001", C, {"target_r": [2.0]}, "Without its best 5% of trades this strategy loses money. The same cap fixed that for the trend committee.",
     "Positive without the best 5% of trades; lower net.", "Add a profit target at twice the risk."),
    ("multi_horizon_child_002", C, {"vol_max": [0.8]}, "Its worst losing stretch was about $4,300 with one contract. Large stops on volatile days are a likely cause.",
     "Smaller drawdown and fewer lost accounts.", "Skip days in the top 20% of the past year's volatility."),
]
# The capped parent sets its target before the stop is scaled, so the child must set it again to keep 2R.
W[2][2]["target_r"] = [2.0]
for i, (cid, parent, grid, hyp, exp, chg) in enumerate(W):
    lineage.create(cid, parent, grid, hyp, exp, chg, f"EXP-{501 + i}", SEED, cfg["challengers"]["max_settings"], {})
n = sum(lineage.load_spec(w[0])["settings"] for w in W)
(ROOT / "research" / "rounds").mkdir(parents=True, exist_ok=True)
(ROOT / "research" / "rounds" / "ROUND-004.yaml").write_text(yaml.safe_dump({
    "round": "ROUND-004", "status": "REGISTERED, NOT RUN", "question": "Can one named change improve a protected strategy's payout economics by more than chance?",
    "challengers": [w[0] for w in W], "trial_budget": n, "max_minutes": 45, "seed": SEED, "datasets": ["nq_2013_2018", "nq_2019_2022"], "ranking_rule": v.rule_hash(),
    "success": "At least $250 more net per attempt than the unchanged parent, one-sided p at most 0.05 divided by all settings tried. A champion must also meet every gate in protocol_v3.yaml",
    "expectation": "A champion is very unlikely. The luck gate needs a Sharpe ratio near 2.7 and the best parent has 1.5",
}, sort_keys=False, width=110))
print(n, "settings registered")
