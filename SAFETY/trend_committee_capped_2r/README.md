# Trend committee, capped winners

`trend_committee_capped_2r` · **PROTECTED, NOT VALIDATED**

Being here means it is preserved. It does not mean the edge is real.

## Rules

- **Entry:** Same entry as the trend committee: all five readings agree at 9:30 CT, enter at the next bar's open.
- **Exit:** Stop 0.25 of the average daily range. Target at twice the risk. Close at 14:59 CT.
- **Size:** 1 MNQ, one trade a day at most.
- **Setting:** `{"target_r": 2.0}` for `vote_bounded`.

## Simulated results, 2017-2022

| | LucidPro 50K | LucidDirect 50K |
|---|--:|--:|
| Evaluation pass rate | 67% | n/a |
| Reached a payout | 46% | 63% |
| Lost before a payout | 53% | 36% |
| Average net per attempt | $2,313 | $2,121 |
| Net at higher costs | $1,833 | $1,683 |
| Net at half the edge | $569 | $587 |
| Net with no edge | -$43 | -$152 |

History: 516 trades, +0.179R each (95% interval +0.07 to +0.29), worst losing stretch 11.1R.

## Tests it fails

- deflated Sharpe probability = 0.040 (limit 0.95)
- family-wise SPA p-value = 0.151 (limit 0.1)
- direct | 1 MNQ: P(account lost before payout) = 0.361 (limit 0.35)

## Known weaknesses

- The cap was added after seeing the original's results on the same data.
- Its published results used a 1.5R target in 2017 and 2R after. The frozen setting is 2R. Both are stored.
- It fails both luck tests.
- It is a version of the original, not a second discovery.
- No independent test exists.
- MNQ fills are assumed. There is no MNQ data.

## Reproduce

```bash
python SAFETY/trend_committee_capped_2r/reproduce.py                            # no market data needed
python SAFETY/trend_committee_capped_2r/reproduce.py --data data/sessions.npz   # every trade and payout figure
```

It runs on the code in `src/` beside this file, never on the live package. Library versions are in `requirements.txt`. Everything else is in `MANIFEST.json`.
