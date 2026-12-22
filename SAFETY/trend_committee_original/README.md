# Trend committee

`trend_committee_original` · **PROTECTED, NOT VALIDATED**

Being here means it is preserved. It does not mean the edge is real.

## Rules

- **Entry:** At 9:30 CT, compare price with five levels: the cash open, VWAP, the prior close, the 26-bar average of 15-minute bars and the 20-day average. If all five agree, buy or sell at the next bar's open.
- **Exit:** Stop 0.25 of the average daily range from the signal price. No target. Close at 14:59 CT.
- **Size:** 1 MNQ, one trade a day at most.
- **Setting:** `{"votes": 5, "time": "9:30"}` for `trend_vote`.

## Simulated results, 2017-2022

| | LucidPro 50K | LucidDirect 50K |
|---|--:|--:|
| Evaluation pass rate | 71% | n/a |
| Reached a payout | 50% | 66% |
| Lost before a payout | 50% | 32% |
| Average net per attempt | $3,148 | $1,492 |
| Net at higher costs | $2,560 | $1,184 |
| Net at half the edge | $665 | $143 |
| Net with no edge | -$66 | -$398 |

History: 516 trades, +0.259R each (95% interval +0.14 to +0.40), worst losing stretch 16.5R.

## Tests it fails

- deflated Sharpe probability = 0.127 (limit 0.95)
- P(pass evaluation) = 0.387 (limit 0.6)
- P(pass) at adverse costs = 0.305 (limit 0.5)

## Known weaknesses

- Ten trades made 47% of its profit.
- It made only +0.03R a trade in 2013-2016, against +0.26R in 2017-2022.
- It was picked as the best of many trials on the same data.
- It trades on about one day in three, so results arrive slowly.
- No independent test exists.
- MNQ fills are assumed. There is no MNQ data.

## Reproduce

```bash
python SAFETY/trend_committee_original/reproduce.py                            # no market data needed
python SAFETY/trend_committee_original/reproduce.py --data data/sessions.npz   # every trade and payout figure
```

It runs on the code in `src/` beside this file, never on the live package. Library versions are in `requirements.txt`. Everything else is in `MANIFEST.json`.
