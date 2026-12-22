# Moving-average trend 8/55

`moving_average_8_55` · slot 4 · **PROTECTED, NOT VALIDATED**

Preserved by the owner's choice. It is not a champion, and its edge is unproven.

## Rules

- **Entry:** On completed 15-minute cash-session bars, trade when the 8-bar average crosses the 55-bar average, in the direction of the cross. Both averages carry over between days. Enter at the next bar's open. No signals after 14:15 CT, and at most two trades a day.
- **Exit:** Trailing stop: 0.25 of the average daily range behind the best price since entry, starting that far from the signal price. No target. Close at 14:59 CT.
- **Size:** 1 MNQ a trade, at most two trades a day.
- **Setting:** `{"fast": 8, "slow": 55, "stop_atr": 0.25}` for `ma_trend`.

## EXP-507: simulated on data already used

**LucidPro 50K**

| | Result | 90% history range |
|---|--:|--:|
| Passes the evaluation | 76.2% | 60.8% to 91.7% |
| Reaches a payout | 60.0% | 37.8% to 82.1% |
| Lost before a payout | 40.0% | 17.9% to 62.0% |
| Average net per attempt | $3,660 | $1,251 to $6,070 |
| Average worst drawdown | $2,116 | $1,919 to $2,312 |

**LucidDirect 50K**

| | Result | 90% history range |
|---|--:|--:|
| Reaches a payout | 72.7% | 53.5% to 91.9% |
| Lost before a payout | 25.1% | 7.9% to 42.4% |
| Average net per attempt | $2,345 | $411 to $4,279 |
| Average worst drawdown | $2,399 | $2,093 to $2,706 |

Simulation error is in `results/EXP-507.md`.

## Known limits

- The 8/55 setting was selected using 2019-2022 data, four of the six years it is scored on. No walk-forward year ever used it.
- It averaged +0.179R a trade in 2019-2022 and only +0.024R in 2017-2018, the years not used to select it.
- Its average trade turns negative without its best 5% of trades: -0.020R, against +0.124R with them.
- Its standalone luck tests are unavailable: deflated Sharpe, family-wise and random-direction. They were never calculated for this setting alone.
- It has the highest 2017-2022 total of the eight settings tried, so its results are flattered.
- The history ranges do not correct for that selection.
- No independent test exists.
- MNQ fills are assumed. There is no MNQ data.

## Reproduce

```bash
python SAFETY/moving_average_8_55/reproduce.py                                      # no market data needed
python SAFETY/moving_average_8_55/reproduce.py --data data/sessions.npz             # every trade
python SAFETY/moving_average_8_55/reproduce.py --data data/sessions.npz --payout    # repeat EXP-507
```

EXP-507 was not repeated when this was locked. Its code, settings and trades were matched by hash instead.

`results/family_walk_forward_other_settings.json` covers settings 8/34 and 13/34, not 8/55.
