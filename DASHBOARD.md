# Research dashboard

**Every dollar and percentage here is simulated. No evaluation has been bought, no real trade made and no payout received.**

- **Validated strategies:** none. **Frozen champions:** none.
- **SAFETY:** 4 strategies, all checks passed.
- **Trials so far:** 440. **Vault rounds run:** 0 of 4 allowed on this data.
- **2023-2026 holdout:** sealed. **EXP-401:** not run.

## SAFETY

Protected by the owner's choice. None is proven. No ranking can remove them.

| Slot | Strategy | Setting | Snapshot | Check | Experiment | Statistically validated | Independently validated |
|--:|---|---|---|---|---|---|---|
| 1 | [Trend committee](SAFETY/trend_committee_original/README.md) | `{"votes": 5, "time": "9:30"}` | `f67c830b6cd2eb84` | passed, 38 files | EXP-300 | no | no, never tested |
| 2 | [Trend committee, capped winners](SAFETY/trend_committee_capped_2r/README.md) | `{"target_r": 2.0}` | `cb46216a34ed11b8` | passed, 38 files | EXP-309 | no | no, never tested |
| 3 | [Multi-horizon sign agreement](SAFETY/multi_horizon_original/README.md) | `{"time": "10:00", "stop_atr": 0.25}` | `e759f3ac1b3aafb0` | passed, 38 files | EXP-300 | no | no, never tested |
| 4 | [Moving-average trend 8/55](SAFETY/moving_average_8_55/README.md) | `{"fast": 8, "slow": 55, "stop_atr": 0.25}` | `d5f77c9976043cc4` | passed, 42 files | EXP-507 | no | no, never tested |

| Strategy | Account | Original net | Passes evaluation | Reaches payout | Lost first |
|---|---|--:|--:|--:|--:|
| Trend committee | LucidPro 50K | $3,148 | 71% | 50% | 50% |
| Trend committee | LucidDirect 50K | $1,492 | n/a | 66% | 32% |
| Trend committee, capped winners | LucidPro 50K | $2,313 | 67% | 46% | 53% |
| Trend committee, capped winners | LucidDirect 50K | $2,121 | n/a | 63% | 36% |
| Multi-horizon sign agreement | LucidPro 50K | $2,216 | 64% | 39% | 61% |
| Multi-horizon sign agreement | LucidDirect 50K | $1,122 | n/a | 56% | 41% |
| Moving-average trend 8/55 | LucidPro 50K | $3,660 | 76% | 60% | 40% |
| Moving-average trend 8/55 | LucidDirect 50K | $2,345 | n/a | 73% | 25% |

**Gates missed, judged at 439 trials**

- **Trend committee:** deflated Sharpe probability. LucidPro 50K also: P(payout); P(account lost before payout); P(payout) at adverse costs.
- **Trend committee with capped winners:** deflated Sharpe probability; family-wise SPA p-value; P(account lost before payout). LucidPro 50K also: P(payout); P(payout) at adverse costs.
- **Multi-horizon sign agreement:** deflated Sharpe probability; family-wise SPA p-value; mean R without the best 5% of trades; P(payout); P(account lost before payout); P(payout) at adverse costs; net per attempt, 90% interval low.
- **Moving-average trend 8/55:** deflated Sharpe probability; mean R without the best 5% of trades. LucidPro 50K also: P(payout); P(account lost before payout); P(payout) at adverse costs. From [EXP-508](research/results/EXP-508.md) at 440 trials, on data partly used to select it. `ma_trend` in the rankings below is a sequence of other settings.

## Active research

Rule: [`configs/vault.yaml`](configs/vault.yaml), hash `ad59dccd5cbd378c`. The top 10% of eligible candidates, rounded up, stays active. A high rank is not evidence of an edge.

### LucidPro 50K

9 of 81 candidates are eligible. Active: `trend_vote`.

Research leaders:

| Strategy | Score | Passes evaluation | Reaches payout (90%) | Lost first | Net per attempt (90%) | Net, higher costs | Net, half edge | Drawdown, median / 95th | Gates met |
|---|--:|--:|---|--:|---|--:|--:|---|--:|
| Trend committee (`trend_vote`) | 90 | 71% | 50% (28% to 73%) | 50% | $3,148 ($556 to $5,741) | $2,560 | $665 | $2,000 / $3,959 | 12/16 |
| Moving-average trend (`ma_trend`) | 60 | 65% | 43% (21% to 65%) | 57% | $2,180 ($115 to $4,246) | $1,249 | $442 | $2,000 / $3,347 | 10/16 |
| Hourly trend committee (`vote_hourly`) | 60 | 63% | 39% (15% to 62%) | 61% | $1,964 (-$28 to $3,956) | $1,066 | $399 | $2,071 / $3,402 | 10/16 |

Related, so not separate discoveries: `trend_vote` and `vote_hourly` (0.56); `noise_area` and `close_anchor_break` (0.51).

Near-duplicates left out: `vote_bounded` of `trend_vote`.

### LucidDirect 50K

9 of 81 candidates are eligible. Active: `vote_bounded`.

Research leaders:

| Strategy | Score | Passes evaluation | Reaches payout (90%) | Lost first | Net per attempt (90%) | Net, higher costs | Net, half edge | Drawdown, median / 95th | Gates met |
|---|--:|--:|---|--:|---|--:|--:|---|--:|
| Trend committee with capped winners (`vote_bounded`) | 89 | n/a | 63% (41% to 86%) | 36% | $2,121 ($15 to $4,227) | $1,683 | $587 | $2,300 / $4,398 | 13/16 |
| Hourly trend committee (`vote_hourly`) | 74 | n/a | 59% (36% to 82%) | 41% | $1,979 (-$64 to $4,023) | $1,020 | $358 | $2,567 / $4,990 | 10/16 |
| Multi-horizon sign agreement (`multi_horizon`) | 53 | n/a | 56% (32% to 81%) | 41% | $1,122 (-$271 to $2,514) | $810 | $154 | $2,569 / $5,048 | 9/16 |

Related, so not separate discoveries: `vote_bounded` and `vote_hourly` (0.62); `noise_area` and `close_anchor_break` (0.51).

Near-duplicates left out: `trend_vote` of `vote_bounded`.

### Champions

| Account | Slot | Strategy | Independently validated |
|---|--:|---|---|
| LucidPro 50K | 1 | empty |  |
| LucidPro 50K | 2 | empty |  |
| LucidPro 50K | 3 | empty |  |
| LucidDirect 50K | 1 | empty |  |
| LucidDirect 50K | 2 | empty |  |
| LucidDirect 50K | 3 | empty |  |

### Challengers

| Challenger | Parent | Change | Settings | Result |
|---|---|---|--:|---|
| `multi_horizon_child_001` | `safety:multi_horizon_original` | Add a profit target at twice the risk. | 1 | registered, not run |
| `multi_horizon_child_002` | `safety:multi_horizon_original` | Skip days in the top 20% of the past year's volatility. | 1 | registered, not run |
| `trend_committee_capped_child_001` | `safety:trend_committee_capped_2r` | Cut the stop distance to 75%. The 2R target is rebuilt from the new stop. | 1 | registered, not run |
| `trend_committee_capped_child_002` | `safety:trend_committee_capped_2r` | Trade only with the 50-day trend. | 1 | registered, not run |
| `trend_committee_child_001` | `safety:trend_committee_original` | Skip days in the top 20% or 10% of the past year's volatility. | 2 | registered, not run |
| `trend_committee_child_002` | `safety:trend_committee_original` | Add a profit target at 3 or 4 times the risk. | 2 | registered, not run |

Family tree:

- `multi_horizon_original`: `multi_horizon_child_001`, `multi_horizon_child_002`
- `trend_committee_capped_2r`: `trend_committee_capped_child_001`, `trend_committee_capped_child_002`
- `trend_committee_original`: `trend_committee_child_001`, `trend_committee_child_002`

## Archive

Nothing is deleted. A candidate can have several reasons. Full list: [`population.json`](research/vault/population.json).

| Reason | LucidPro | LucidDirect |
|---|--:|--:|
| Failed statistical validation | 83 | 83 |
| Excessive account failure probability | 65 | 51 |
| Excessive sensitivity to costs | 48 | 63 |
| Poor risk-adjusted performance | 53 | 53 |
| Excessive drawdown | 49 | 49 |
| Negative net payout economics | 35 | 49 |
| Ranked below the active top 10% | 8 | 8 |
| Insufficient trades | 4 | 4 |
| Invalid experiment | 3 | 3 |
| Duplicate or near-duplicate strategy | 1 | 1 |

## Data

| Dataset | Dates | Kind | Still unseen | Used by |
|---|---|---|---|---|
| `nq_2013_2018` | 2013-01-01 to 2018-12-31 | development | **no** | rounds 1 to 3 |
| `nq_2019_2022` | 2019-01-01 to 2022-12-31 | reused validation | **no** | rounds 1 to 3 |
| `nq_2023_2026` | 2023-01-01 to 2026-12-18 | sealed holdout | yes | nobody |
| `nq_2010_2012` | 2010-06-06 to 2012-12-31 | independent historical | yes | reserved for EXP-401 |
| `nq_forward` | 2026-12-23 to open | prospective forward | yes | nobody |

One-shot tests registered here: none. EXP-401 is registered in [`research/experiments`](research/experiments/EXP-401.yaml).

## Trials

- 440 counted, across every round and descendant. The count cannot go down.
- This round: 0 settings.
- Each strategy was also viewed on 6 account and size combinations. Those views are not in the count, so payout figures are somewhat flattering.

## Gaps in the evidence

- No strategy has been tested on data that did not shape it.
- There is no MNQ data, so slippage is assumed.
- Prices and several account rules still need Lucid's confirmation.
- The payout ranges come from resampling the same six years. They cannot show what a different market would do.
