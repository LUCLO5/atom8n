# Trend Committee: every version on record

**No version has been chosen, and none is validated.** All results are simulated, on 2017-2022 data that shaped the strategy. One MNQ per trade.

| Version | Setting | Hash | Trades | Average trade |
|---|---|---|--:|--:|
| **TC-1 original** | `{"votes": 5, "time": "9:30"}` | `f67c830b6cd2eb84` | 516 | +0.26R |
| **TC-2 capped winners** | `{"target_r": 2.0}` | `cb46216a34ed11b8` | 516 | +0.18R |
| **TC-3 hourly** | `{"stop_atr": 0.2}` | `86623fd1cbde0eb3` | 1509 | +0.09R |
| **TC-4 pre-market** | `{"stop_atr": 0.12, "exit": "8:25"}` | `2ec914a55f2da5ff` | 471 | +0.01R |

| Version | Account | Passes evaluation | Reaches payout | Lost first | Net per attempt (90% range) | Net, half edge |
|---|---|--:|--:|--:|---|--:|
| TC-1 original | LucidPro | 71% | 50% | 50% | $3,148 ($556 to $5,741) | $665 |
| TC-1 original | LucidDirect | n/a | 66% | 32% | $1,492 ($26 to $2,958) | $143 |
| TC-2 capped winners | LucidPro | 67% | 46% | 53% | $2,313 ($115 to $4,510) | $569 |
| TC-2 capped winners | LucidDirect | n/a | 63% | 36% | $2,121 ($15 to $4,227) | $587 |
| TC-3 hourly | LucidPro | 63% | 39% | 61% | $1,964 (-$28 to $3,956) | $399 |
| TC-3 hourly | LucidDirect | n/a | 59% | 41% | $1,979 (-$64 to $4,023) | $358 |
| TC-4 pre-market | LucidPro | 17% | 1% | 88% | -$166 (-$323 to -$8) | -$174 |
| TC-4 pre-market | LucidDirect | n/a | 2% | 81% | -$486 (-$667 to -$306) | -$500 |

## How they differ

- **TC-1 original:** All five readings agree at 9:30 CT. No target.
- **TC-2 capped winners:** Same entry. Profit target at 2R.
- **TC-3 hourly:** Same vote at 9:30, 10:30, 11:30 and 12:30 CT, up to three trades a day. Target 1.5R.
- **TC-4 pre-market:** A similar vote at 7:00 CT. Rejected: it made almost nothing.

TC-2's results used a 1.5R target in 2017 and 2R after. With 2R in every year it averages +0.19R, and nets $2,370 on Pro and $2,210 on Direct.

## Gates missed

- **TC-1 original, LucidPro:** deflated Sharpe probability: 0.087, needs 0.95; P(payout): 0.503, needs 0.6; P(account lost before payout): 0.496, needs 0.35; P(payout) at adverse costs: 0.452, needs 0.5.
- **TC-1 original, LucidDirect:** deflated Sharpe probability: 0.087, needs 0.95.
- **TC-2 capped winners, LucidPro:** deflated Sharpe probability: 0.042, needs 0.95; family-wise SPA p-value: 0.154, needs 0.1; P(payout): 0.465, needs 0.6; P(account lost before payout): 0.534, needs 0.35; P(payout) at adverse costs: 0.403, needs 0.5.
- **TC-2 capped winners, LucidDirect:** deflated Sharpe probability: 0.042, needs 0.95; family-wise SPA p-value: 0.154, needs 0.1; P(account lost before payout): 0.361, needs 0.35.
- **TC-3 hourly, LucidPro:** deflated Sharpe probability: 0.018, needs 0.95; family-wise SPA p-value: 0.387, needs 0.1; P(payout): 0.387, needs 0.6; P(account lost before payout): 0.613, needs 0.35; P(payout) at adverse costs: 0.272, needs 0.5; net per attempt, 90% interval low: -28.222, needs 0.
- **TC-3 hourly, LucidDirect:** deflated Sharpe probability: 0.018, needs 0.95; family-wise SPA p-value: 0.387, needs 0.1; P(payout): 0.590, needs 0.6; P(account lost before payout): 0.406, needs 0.35; P(payout) at adverse costs: 0.456, needs 0.5; net per attempt, 90% interval low: -63.937, needs 0.

## Known weaknesses

- **TC-1 original:** Ten trades made 47% of its profit. It made only +0.03R a trade in 2013-2016, against +0.26R in 2017-2022. It was picked as the best of many trials on the same data. It trades on about one day in three, so results arrive slowly. No independent test exists. MNQ fills are assumed. There is no MNQ data.
- **TC-2 capped winners:** The cap was added after seeing the original's results on the same data. Its published results used a 1.5R target in 2017 and 2R after. The frozen setting is 2R. Both are stored. It fails both luck tests. It is a version of the original, not a second discovery. No independent test exists. MNQ fills are assumed. There is no MNQ data.
- **TC-3 hourly:** It fails the luck tests. No independent test exists. It is a variation of the original.

## Assumptions

- **Execution:** Market entry at the next bar's open, stop before target inside a bar, targets need a trade through, flat by 14:59 CT.
- **Costs:** MNQ $0.50 a side plus about 1 point of slippage a side at an index of 28,000. Assumed: there is no MNQ data.
- **Account rules:** LucidPro 50K / 2026-12-21 / 6ebf07a81dda; LucidDirect 50K / 2026-12-21 / b81369aad62b.

The JSON file beside this one has full hashes, commits and the 9 other settings that were tried.
