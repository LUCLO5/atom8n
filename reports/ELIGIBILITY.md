# Champion eligibility of the four SAFETY slots

Built from saved results on 2026-12-22. Nothing was run, and no criterion changed. All payout figures are simulated.

## Conclusion

**None of the four strategies is eligible, on either account.** Every one fails the main luck test. None has been tested on data that did not shape it.

| Slot | Strategy | Pro: gates missed | Direct: gates missed | Eligible | Independently validated |
|--:|---|--:|--:|---|---|
| 1 | Trend committee | 4 of 16 | 1 of 16 | **No** | No, never tested |
| 2 | Trend committee, capped winners | 5 of 16 | 3 of 16 | **No** | No, never tested |
| 3 | Multi-horizon sign agreement | 7 of 16 | 7 of 16 | **No** | No, never tested |
| 4 | Moving-average trend 8/55 | 5 of 16 | 2 of 16 | **No** | No, never tested |

That is 34 misses in 128 checks. All 128 were evaluated.

**Closest:** the trend committee on LucidDirect misses one gate, the deflated Sharpe test, by a wide margin: 0.087 against 0.95. Close on count is not close to passing.

"Pass" below means a saved number clears its threshold on reused 2017-2022 data. It is not evidence from unseen data.

## Slot 1: Trend committee

`trend_committee_original` · `f67c830b6cd2eb84` · `{"votes": 5, "time": "9:30"}`

| Gate | Needs | LucidPro | | LucidDirect | |
|---|---|--:|---|--:|---|
| Average trade, low end of 95% range | above 0 | +0.134R | pass | +0.134R | pass |
| Profit factor | at least 1.10 | 1.508 | pass | 1.508 | pass |
| Average trade at higher costs | above 0 | +0.229R | pass | +0.229R | pass |
| Deflated Sharpe probability | at least 0.95 | 0.087 | **FAIL** | 0.087 | **FAIL** |
| Family-wise SPA p-value | at most 0.10 | 0.0350 | pass | 0.0350 | pass |
| Share of positive years | at least 0.60 | 1.000 | pass | 1.000 | pass |
| Worst market regime | above -0.10R | +0.051R | pass | +0.051R | pass |
| Share of the settings grid profitable | at least 0.60 | 1.000 | pass | 1.000 | pass |
| Random-direction p-value | at most 0.05 | 0.0199 | pass | 0.0199 | pass |
| Average trade without the best 5% | above 0 | +0.033R | pass | +0.033R | pass |
| Reaches a payout | at least 60% | 50.35% | **FAIL** | 66.35% | pass |
| Account lost before a payout | at most 35% | 49.60% | **FAIL** | 31.75% | pass |
| Reaches a payout at higher costs | at least 50% | 45.17% | **FAIL** | 59.92% | pass |
| Payout rate above the no-edge control | at least 10 points | 45.47% | pass | 60.17% | pass |
| Net at half the edge | above $0 | $665 | pass | $143 | pass |
| Net, low end of 90% range | above $0 | $556 | pass | $26 | pass |

- **Overall:** not eligible. 4 missed on Pro, 1 on Direct.
- **Evidence:** Selection-affected. Its setting was picked on earlier years only, in every year. But 2017-2022 has been scored many times, and it was singled out as the best of many trials.
- **Source:** `research/vault/population.json, candidates.trend_vote.gates`, at 439 trials. Original record: `reports/results_v2/trend_vote.json`.
- **Ranking:** left out on LucidDirect as a near-duplicate of `vote_bounded`, which also blocks it there.

## Slot 2: Trend committee, capped winners

`trend_committee_capped_2r` · `cb46216a34ed11b8` · `{"target_r": 2.0}`

| Gate | Needs | LucidPro | | LucidDirect | |
|---|---|--:|---|--:|---|
| Average trade, low end of 95% range | above 0 | +0.072R | pass | +0.072R | pass |
| Profit factor | at least 1.10 | 1.362 | pass | 1.362 | pass |
| Average trade at higher costs | above 0 | +0.152R | pass | +0.152R | pass |
| Deflated Sharpe probability | at least 0.95 | 0.042 | **FAIL** | 0.042 | **FAIL** |
| Family-wise SPA p-value | at most 0.10 | 0.1540 | **FAIL** | 0.1540 | **FAIL** |
| Share of positive years | at least 0.60 | 1.000 | pass | 1.000 | pass |
| Worst market regime | above -0.10R | +0.109R | pass | +0.109R | pass |
| Share of the settings grid profitable | at least 0.60 | 1.000 | pass | 1.000 | pass |
| Random-direction p-value | at most 0.05 | 0.0149 | pass | 0.0149 | pass |
| Average trade without the best 5% | above 0 | +0.083R | pass | +0.083R | pass |
| Reaches a payout | at least 60% | 46.50% | **FAIL** | 63.15% | pass |
| Account lost before a payout | at most 35% | 53.45% | **FAIL** | 36.08% | **FAIL** |
| Reaches a payout at higher costs | at least 50% | 40.25% | **FAIL** | 57.90% | pass |
| Payout rate above the no-edge control | at least 10 points | 39.43% | pass | 46.52% | pass |
| Net at half the edge | above $0 | $569 | pass | $587 | pass |
| Net, low end of 90% range | above $0 | $115 | pass | $15 | pass |

- **Overall:** not eligible. 5 missed on Pro, 3 on Direct.
- **Evidence:** Selection-affected. The profit cap was added after seeing the original's results on the same data.
- **Source:** `research/vault/population.json, candidates.vote_bounded.gates`, at 439 trials. Original record: `research/results/EXP-309.json`.
- **Ranking:** left out on LucidPro as a near-duplicate of `trend_vote`, which also blocks it there.
- **Setting:** these gates score the walk-forward record, which used a 1.5R target in 2017 and 2R after.

For the exact 2R setting in every year, only these results are on record:

| Gate | Needs | LucidPro | | LucidDirect | |
|---|---|--:|---|--:|---|
| Reaches a payout | at least 60% | 46.92% | **FAIL** | 63.85% | pass |
| Account lost before a payout | at most 35% | 53.08% | **FAIL** | 35.55% | **FAIL** |
| Reaches a payout at higher costs | at least 50% | 40.92% | **FAIL** | 58.65% | pass |
| Payout rate above the no-edge control | at least 10 points | 40.02% | pass | 47.32% | pass |
| Net at half the edge | above $0 | $580 | pass | $591 | pass |

Its luck tests, other trading gates and 90% net range were **not evaluated** for 2R alone. It already fails on both accounts without them. Source: `SAFETY/trend_committee_capped_2r/expected/frozen.json`.

## Slot 3: Multi-horizon sign agreement

`multi_horizon_original` · `e759f3ac1b3aafb0` · `{"time": "10:00", "stop_atr": 0.25}`

| Gate | Needs | LucidPro | | LucidDirect | |
|---|---|--:|---|--:|---|
| Average trade, low end of 95% range | above 0 | +0.041R | pass | +0.041R | pass |
| Profit factor | at least 1.10 | 1.305 | pass | 1.305 | pass |
| Average trade at higher costs | above 0 | +0.118R | pass | +0.118R | pass |
| Deflated Sharpe probability | at least 0.95 | 0.007 | **FAIL** | 0.007 | **FAIL** |
| Family-wise SPA p-value | at most 0.10 | 0.5810 | **FAIL** | 0.5810 | **FAIL** |
| Share of positive years | at least 0.60 | 0.833 | pass | 0.833 | pass |
| Worst market regime | above -0.10R | -0.086R | pass | -0.086R | pass |
| Share of the settings grid profitable | at least 0.60 | 1.000 | pass | 1.000 | pass |
| Random-direction p-value | at most 0.05 | 0.0149 | pass | 0.0149 | pass |
| Average trade without the best 5% | above 0 | -0.053R | **FAIL** | -0.053R | **FAIL** |
| Reaches a payout | at least 60% | 39.15% | **FAIL** | 56.33% | **FAIL** |
| Account lost before a payout | at most 35% | 60.82% | **FAIL** | 40.60% | **FAIL** |
| Reaches a payout at higher costs | at least 50% | 33.00% | **FAIL** | 49.05% | **FAIL** |
| Payout rate above the no-edge control | at least 10 points | 32.80% | pass | 46.10% | pass |
| Net at half the edge | above $0 | $552 | pass | $154 | pass |
| Net, low end of 90% range | above $0 | -$70 | **FAIL** | -$271 | **FAIL** |

- **Overall:** not eligible. 7 missed on Pro, 7 on Direct.
- **Evidence:** Selection-affected. Its setting was picked on earlier years only, in every year. But the period is reused, and it was chosen for SAFETY after all results were known.
- **Source:** `research/vault/population.json, candidates.multi_horizon.gates`, at 439 trials. Original record: `reports/results/multi_horizon.json`.

## Slot 4: Moving-average trend 8/55

`moving_average_8_55` · `d5f77c9976043cc4` · `{"fast": 8, "slow": 55, "stop_atr": 0.25}`

| Gate | Needs | LucidPro | | LucidDirect | |
|---|---|--:|---|--:|---|
| Average trade, low end of 95% range | above 0 | +0.051R | pass | +0.051R | pass |
| Profit factor | at least 1.10 | 1.380 | pass | 1.380 | pass |
| Average trade at higher costs | above 0 | +0.094R | pass | +0.094R | pass |
| Deflated Sharpe probability | at least 0.95 | 0.060 | **FAIL** | 0.060 | **FAIL** |
| Family-wise SPA p-value | at most 0.10 | 0.0885 | pass | 0.0885 | pass |
| Share of positive years | at least 0.60 | 0.833 | pass | 0.833 | pass |
| Worst market regime | above -0.10R | -0.021R | pass | -0.021R | pass |
| Share of the settings grid profitable | at least 0.60 | 1.000 | pass | 1.000 | pass |
| Random-direction p-value | at most 0.05 | 0.0050 | pass | 0.0050 | pass |
| Average trade without the best 5% | above 0 | -0.020R | **FAIL** | -0.020R | **FAIL** |
| Reaches a payout | at least 60% | 59.95% | **FAIL** | 72.70% | pass |
| Account lost before a payout | at most 35% | 39.98% | **FAIL** | 25.12% | pass |
| Reaches a payout at higher costs | at least 50% | 48.88% | **FAIL** | 63.15% | pass |
| Payout rate above the no-edge control | at least 10 points | 52.95% | pass | 60.22% | pass |
| Net at half the edge | above $0 | $886 | pass | $523 | pass |
| Net, low end of 90% range | above $0 | $1,251 | pass | $411 | pass |

- **Overall:** not eligible. 5 missed on Pro, 2 on Direct.
- **Evidence:** Selection-affected, most of the four. The setting itself was picked on 2019-2022, inside the scored period, so it has no walk-forward record.
- **Source:** `research/results/EXP-508.json, gates`, at 440 trials. Original record: `research/results/EXP-507.json`.
- **Ranking:** not ranked, by the owner's instruction to keep it apart from the leaderboard.

## Reconciliation with the code

- **Sixteen gates per account.** `vault.lab.gates` returns ten trading gates and six payout gates. This report uses the same list in the same order, and rechecks every verdict against `configs/protocol_v3.yaml` and `configs/vault.yaml`.
- **Minimum trades is a precondition,** not a seventeenth gate. With fewer than 200 trades nothing else is judged. All four have at least 516.
- **A champion must also be ranked and have an empty slot.** `vault.round.run` only considers ranked candidates, and `champions.freeze` refuses any with a missed gate. All six slots are empty.
- **Different trial counts.** Slots 1 to 3 were judged at 439 trials and slot 4 at 440. A higher count only lowers the deflated Sharpe score, which all four already fail.
- **Slot 4 has two records.** The code would judge the `ma_trend` family on its walk-forward record of other settings, which misses 6 gates on Pro and 7 on Direct. EXP-508 judged 8/55 itself. Neither qualifies, and they are kept apart.
- **Slot 2 on the dashboard** shows this same walk-forward record, and does not say that 2017 used a 1.5R target.
- **Older counts differ.** Rounds 1 to 3 used 9, 13 and 15 gates, so their reports show other totals. The blind-test rule still uses the 15 from round 3; the sixteenth, on the 90% net range, applies to champions only.

## What is missing

- **For all four:** any result on unseen data.
- **Slot 2:** most gates for the exact 2R setting, as listed above.
- **Slot 4:** a walk-forward record. It cannot exist on data already used to pick the setting.
- **Slots 1 to 3:** the deflated Sharpe score at 440 trials. It would be slightly lower and still fail.

None of these was filled in. Each needs approval, and only unseen data could change the picture.

## Next validation step

| Slot | Next step | Needs from the owner |
|--:|---|---|
| 1 | Register a forward watch of the frozen strategy on days after registration | Approval and a source of new NQ data |
| 2 | Run EXP-401 once, exactly as frozen, on June 2010 to December 2012 | Approval to buy that data |
| 3 | Register a forward watch, as for slot 1 | Approval and a source of new NQ data |
| 4 | Register a forward watch, as for slot 1 | Approval and a source of new NQ data |

- **Why only slot 2 has a historical test:** the unseen 2010-2012 period is reserved for EXP-401, which covers slot 2's exact setting. The rules refuse it to anyone else.
- **Forward tests are slow.** If the measured edge is real, slot 1 needs a median of 183 trades and slot 2 about 252: roughly two and three years. Slots 3 and 4 have no estimate.
- **Watching several at once** gives luck several chances. The rules set a 5% error rate for each watch and say nothing about sharing it. Settle that before registering more than one.
- **A pass would not make a champion.** It would record independent validation, which is stronger evidence than any gate here. But the champion rule still needs every gate met on the old data, and has no exception for a strategy validated later.
- **The 2023-2026 holdout stays closed.** Opening it needs a strategy that meets the blind-test rule, and none does.
