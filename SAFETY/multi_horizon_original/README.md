# Multi-horizon sign agreement

`multi_horizon_original` · **PROTECTED, NOT VALIDATED**

Being here means it is preserved. It does not mean the edge is real.

## Rules

- **Entry:** At 10:00 CT, check three signs: the overnight gap, the move since the cash open, and price against VWAP. If all three agree, enter that way at the next bar's open.
- **Exit:** Stop 0.25 of the average daily range. No target. Close at 14:59 CT.
- **Size:** 1 MNQ, one trade a day at most.
- **Setting:** `{"time": "10:00", "stop_atr": 0.25}` for `multi_horizon`.

## Simulated results, 2017-2022

| | LucidPro 50K | LucidDirect 50K |
|---|--:|--:|
| Evaluation pass rate | 64% | n/a |
| Reached a payout | 39% | 56% |
| Lost before a payout | 61% | 41% |
| Average net per attempt | $2,216 | $1,122 |
| Net at higher costs | $1,623 | $810 |
| Net at half the edge | $552 | $154 |
| Net with no edge | -$8 | -$318 |

History: 598 trades, +0.148R each (95% interval +0.04 to +0.26), worst losing stretch 20.7R.

## Tests it fails

- deflated Sharpe probability = 0.023 (limit 0.95)
- family-wise SPA p-value = 0.225 (limit 0.1)

## Known weaknesses

- It fails both luck tests.
- Its worst losing stretch was 20.7R, about $4,400 with one MNQ, against a $2,000 loss limit.
- It is also an intraday trend bet, so it tends to win and lose with the trend committee.
- No independent test exists.
- MNQ fills are assumed. There is no MNQ data.

## Reproduce

```bash
python SAFETY/multi_horizon_original/reproduce.py                            # no market data needed
python SAFETY/multi_horizon_original/reproduce.py --data data/sessions.npz   # every trade and payout figure
```

It runs on the code in `src/` beside this file, never on the live package. Library versions are in `requirements.txt`. Everything else is in `MANIFEST.json`.
