"""Consolidated champion eligibility of the four SAFETY slots. Reads saved results only and calculates no new statistic.

It recomputes each verdict from the saved value and the frozen threshold, and stops if a stored verdict disagrees.
"""

import json

import yaml

from atom8n.config import ROOT, load_yaml
from atom8n.vault import champions, datasets, forward, oneshot, safety, trials
from atom8n.vault.store import Events

A = ("pro", "direct")
NAME = {"pro": "LucidPro", "direct": "LucidDirect"}
S, Y = (load_yaml("protocol_v3.yaml")["gates"][k] for k in ("statistical", "payout"))
usd, dec, pct = (lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}"), (lambda x: f"{x:.3f}"), (lambda x: f"{100 * x:.2f}%")
R3, P4 = (lambda x: f"{x:+.3f}R"), (lambda x: f"{x:.4f}")
# Stored name, plain name, operator, limit, what it needs, format. The order is that of vault.lab.gates.
GATES = [
    ("OOS mean net R, 95% CI low", "Average trade, low end of 95% range", ">", S["mean_net_r_ci95_low_above"], "above 0", R3), ("OOS profit factor", "Profit factor", ">=", S["profit_factor_min"], "at least 1.10", dec),
    ("OOS mean R at adverse costs", "Average trade at higher costs", ">", S["adverse_cost_mean_r_above"], "above 0", R3), ("deflated Sharpe probability", "Deflated Sharpe probability", ">=", S["deflated_sharpe_min"], "at least 0.95", dec),
    ("family-wise SPA p-value", "Family-wise SPA p-value", "<=", S["spa_p_max"], "at most 0.10", P4), ("share of positive years", "Share of positive years", ">=", S["positive_year_share_min"], "at least 0.60", dec),
    ("worst regime mean R", "Worst market regime", ">", S["worst_regime_mean_r_above"], "above -0.10R", R3), ("share of grid that is profitable", "Share of the settings grid profitable", ">=", S["neighbour_positive_share_min"], "at least 0.60", dec),
    ("random-direction p-value", "Random-direction p-value", "<=", S["random_direction_p_max"], "at most 0.05", P4), ("mean R without the best 5% of trades", "Average trade without the best 5%", ">", S["mean_r_without_best_5pct_above"], "above 0", R3),
    ("P(payout)", "Reaches a payout", ">=", Y["p_payout_min"], "at least 60%", pct), ("P(account lost before payout)", "Account lost before a payout", "<=", Y["p_fail_before_payout_max"], "at most 35%", pct),
    ("P(payout) at adverse costs", "Reaches a payout at higher costs", ">=", Y["adverse_p_payout_min"], "at least 50%", pct), ("P(payout) above no-edge control", "Payout rate above the no-edge control", ">=", Y["p_payout_over_no_edge_min"], "at least 10 points", pct),
    ("expected net cash if half the edge is real", "Net at half the edge", ">", Y["half_edge_expected_net_above"], "above $0", usd), ("net per attempt, 90% interval low", "Net, low end of 90% range", ">", load_yaml("vault.yaml")["champions"]["net_low_above"], "above $0", usd),
]
POP = json.loads((ROOT / "research/vault/population.json").read_text())
C, RANK = POP["candidates"], POP["ranking"]
E508 = json.loads((ROOT / "research/results/EXP-508.json").read_text())
EV = Events()
CHECK = safety.verify(run=False)
KEY = dict(zip(safety.IDS, ("trend_vote", "vote_bounded", "multi_horizon", None)))
AFFECTED = {
    "trend_committee_original": "Selection-affected. Its setting was picked on earlier years only, in every year. But 2017-2022 has been scored many times, and it was singled out as the best of many trials.",
    "trend_committee_capped_2r": "Selection-affected. The profit cap was added after seeing the original's results on the same data.",
    "multi_horizon_original": "Selection-affected. Its setting was picked on earlier years only, in every year. But the period is reused, and it was chosen for SAFETY after all results were known.",
    "moving_average_8_55": "Selection-affected, most of the four. The setting itself was picked on 2019-2022, inside the scored period, so it has no walk-forward record.",
}

rows = []
for n, sid in enumerate(safety.IDS, 1):
    k = KEY[sid]
    g = C[k]["gates"] if k else E508["gates"]
    for p in A:
        assert [x["name"] for x in g[p]] == [x[0] for x in GATES], "the gate list in the code and in this report differ"
        for x, (_, _, op, lim, _, _) in zip(g[p], GATES):
            assert x["limit"] == lim and x["ok"] == bool(oneshot.OPS[op](x["value"], lim)), (sid, p, x)
    m = safety.manifest(sid)
    if k:
        assert C[k]["setting"] == m["frozen_params"]
    rows.append({"slot": n, "id": sid, "title": m["title"], "digest": CHECK[sid]["digest"], "setting": m["frozen_params"], "gates": g, "trials": C[k]["now"]["trials"] if k else E508["trials"],
                 "missed": {p: [x["name"] for x in g[p] if not x["ok"]] for p in A}, "exact": k is None or all(v == m["frozen_params"] for v in C[k]["schedule"].values()),
                 "source": f"research/vault/population.json, candidates.{k}.gates" if k else "research/results/EXP-508.json, gates", "original": C[k]["original"]["file"] if k else "research/results/EXP-507.json",
                 "ranked": {p: (k in RANK[p]["order"]) if k else None for p in A}, "twin": {p: RANK[p]["duplicates"].get(k) if k else None for p in A}, "evidence": AFFECTED[sid],
                 "independent": [r["outcome"] for r in EV.of("INDEPENDENT_RESULT") if r["id"] == sid]})
F = json.loads((safety.SAFETY / "trend_committee_capped_2r/expected/frozen.json").read_text())["account"]
exact = {}
for p in A:
    b, a, h, z = (F[f"{p} | {s}"] for s in ("baseline", "adverse", "half_edge", "no_edge"))
    v = [b["p_payout"], b["p_fail_before_payout"], a["p_payout"], b["p_payout"] - z["p_payout"], h["expected_net"]]
    exact[p] = [{"name": GATES[10 + i][0], "value": x, "ok": bool(oneshot.OPS[GATES[10 + i][2]](x, GATES[10 + i][3]))} for i, x in enumerate(v)]
eligible = [(r["id"], p) for r in rows for p in A if not r["missed"][p] and r["ranked"][p]]
assert not eligible and not champions.current(EV) and not any(r["independent"] for r in rows)
spec401 = yaml.safe_load((ROOT / "research/experiments/EXP-401.yaml").read_text())
data = datasets.view(EV)
assert spec401["rule"] == "vote_bounded" and spec401["frozen_params"] == rows[1]["setting"] and data["nq_2010_2012"]["reserved_for"] == "EXP-401"
assert not list(forward.FOLDER.glob("*/plan.yaml")), "a forward plan exists; update the next steps"
bad = sum(len(r["missed"][p]) for r in rows for p in A)
out = {"eligible": 0, "slots": rows, "slot_2_exact_2r": exact, "gates_per_account": len(GATES), "checks": len(GATES) * 8, "missed": bad, "trials_now": trials.count(EV)}
(ROOT / "reports/eligibility.json").write_text(json.dumps(out, indent=1, default=float))

T = {"trend_committee_original": 183, "trend_committee_capped_2r": 252}
L = ["# Champion eligibility of the four SAFETY slots", "", "Built from saved results on 2026-12-22. Nothing was run, and no criterion changed. All payout figures are simulated.", "", "## Conclusion", "",
     "**None of the four strategies is eligible, on either account.** Every one fails the main luck test. None has been tested on data that did not shape it.", "",
     "| Slot | Strategy | Pro: gates missed | Direct: gates missed | Eligible | Independently validated |", "|--:|---|--:|--:|---|---|",
     *[f"| {r['slot']} | {r['title']} | {len(r['missed']['pro'])} of 16 | {len(r['missed']['direct'])} of 16 | **No** | No, never tested |" for r in rows], "",
     f"That is {bad} misses in {len(GATES) * 8} checks. All {len(GATES) * 8} were evaluated.", "", "**Closest:** the trend committee on LucidDirect misses one gate, the deflated Sharpe test, by a wide margin: 0.087 against 0.95. Close on count is not close to passing.", "",
     "\"Pass\" below means a saved number clears its threshold on reused 2017-2022 data. It is not evidence from unseen data.", ""]
for r in rows:
    fails = {p: len(r["missed"][p]) for p in A}
    L += [f"## Slot {r['slot']}: {r['title']}", "", f"`{r['id']}` · `{r['digest'][:16]}` · `{json.dumps(r['setting'])}`", "", "| Gate | Needs | LucidPro | | LucidDirect | |", "|---|---|--:|---|--:|---|"]
    for (_, name, _, _, need, f), a, b in zip(GATES, r["gates"]["pro"], r["gates"]["direct"]):
        L.append(f"| {name} | {need} | {f(a['value'])} | {'pass' if a['ok'] else '**FAIL**'} | {f(b['value'])} | {'pass' if b['ok'] else '**FAIL**'} |")
    L += ["", f"- **Overall:** not eligible. {fails['pro']} missed on Pro, {fails['direct']} on Direct.", f"- **Evidence:** {r['evidence']}", f"- **Source:** `{r['source']}`, at {r['trials']} trials. Original record: `{r['original']}`.",
          *([f"- **Ranking:** left out on {NAME[p]} as a near-duplicate of `{r['twin'][p]}`, which also blocks it there." for p in A if r["twin"][p]]),
          *(["- **Ranking:** not ranked, by the owner's instruction to keep it apart from the leaderboard."] if r["ranked"]["pro"] is None else [])]
    if not r["exact"]:
        L += ["- **Setting:** these gates score the walk-forward record, which used a 1.5R target in 2017 and 2R after.", "", "For the exact 2R setting in every year, only these results are on record:", "", "| Gate | Needs | LucidPro | | LucidDirect | |", "|---|---|--:|---|--:|---|"]
        for (_, name, _, _, need, f), a, b in zip(GATES[10:15], exact["pro"], exact["direct"]):
            L.append(f"| {name} | {need} | {f(a['value'])} | {'pass' if a['ok'] else '**FAIL**'} | {f(b['value'])} | {'pass' if b['ok'] else '**FAIL**'} |")
        L += ["", "Its luck tests, other trading gates and 90% net range were **not evaluated** for 2R alone. It already fails on both accounts without them. Source: `SAFETY/trend_committee_capped_2r/expected/frozen.json`."]
    L.append("")
L += ["## Reconciliation with the code", "", "- **Sixteen gates per account.** `vault.lab.gates` returns ten trading gates and six payout gates. This report uses the same list in the same order, and rechecks every verdict against `configs/protocol_v3.yaml` and `configs/vault.yaml`.",
      "- **Minimum trades is a precondition,** not a seventeenth gate. With fewer than 200 trades nothing else is judged. All four have at least 516.", "- **A champion must also be ranked and have an empty slot.** `vault.round.run` only considers ranked candidates, and `champions.freeze` refuses any with a missed gate. All six slots are empty.",
      "- **Different trial counts.** Slots 1 to 3 were judged at 439 trials and slot 4 at 440. A higher count only lowers the deflated Sharpe score, which all four already fail.", "- **Slot 4 has two records.** The code would judge the `ma_trend` family on its walk-forward record of other settings, which misses "
      f"{sum(not x['ok'] for x in C['ma_trend']['gates']['pro'])} gates on Pro and {sum(not x['ok'] for x in C['ma_trend']['gates']['direct'])} on Direct. EXP-508 judged 8/55 itself. Neither qualifies, and they are kept apart.",
      "- **Slot 2 on the dashboard** shows this same walk-forward record, and does not say that 2017 used a 1.5R target.",
      "- **Older counts differ.** Rounds 1 to 3 used 9, 13 and 15 gates, so their reports show other totals. The blind-test rule still uses the 15 from round 3; the sixteenth, on the 90% net range, applies to champions only.", "",
      "## What is missing", "", "- **For all four:** any result on unseen data.", "- **Slot 2:** most gates for the exact 2R setting, as listed above.", "- **Slot 4:** a walk-forward record. It cannot exist on data already used to pick the setting.", "- **Slots 1 to 3:** the deflated Sharpe score at 440 trials. It would be slightly lower and still fail.", "",
      "None of these was filled in. Each needs approval, and only unseen data could change the picture.", "", "## Next validation step", "", "| Slot | Next step | Needs from the owner |", "|--:|---|---|",
      "| 1 | Register a forward watch of the frozen strategy on days after registration | Approval and a source of new NQ data |", "| 2 | Run EXP-401 once, exactly as frozen, on June 2010 to December 2012 | Approval to buy that data |",
      "| 3 | Register a forward watch, as for slot 1 | Approval and a source of new NQ data |", "| 4 | Register a forward watch, as for slot 1 | Approval and a source of new NQ data |", "",
      "- **Why only slot 2 has a historical test:** the unseen 2010-2012 period is reserved for EXP-401, which covers slot 2's exact setting. The rules refuse it to anyone else.", f"- **Forward tests are slow.** If the measured edge is real, slot 1 needs a median of {T['trend_committee_original']} trades and slot 2 about {T['trend_committee_capped_2r']}: roughly two and three years. Slots 3 and 4 have no estimate.",
      "- **Watching several at once** gives luck several chances. The rules set a 5% error rate for each watch and say nothing about sharing it. Settle that before registering more than one.",
      "- **A pass would not make a champion.** It would record independent validation, which is stronger evidence than any gate here. But the champion rule still needs every gate met on the old data, and has no exception for a strategy validated later.", "- **The 2023-2026 holdout stays closed.** Opening it needs a strategy that meets the blind-test rule, and none does.", ""]
(ROOT / "reports/ELIGIBILITY.md").write_text("\n".join(L))
print("eligible: 0; missed:", {r["slot"]: {p: len(r["missed"][p]) for p in A} for r in rows}, "total", bad)
