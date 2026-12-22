# Method

This describes rounds 1 and 2. Round 3 adds a [blind-testing protocol](BLIND_TESTING_PROTOCOL.md) and replaces our internal account limits with [Lucid's own rules](RULES_AUDIT.md).

## Data

Databento `GLBX.MDP3`, `ohlcv-1m`, parent symbol `NQ.FUT`. Checksums match the vendor's manifest.

| | |
|---|---|
| Raw rows | 6,512,647 |
| Calendar-spread rows removed | 536,352 |
| Duplicate, out-of-order or invalid rows | 0 |
| Sessions | 3,593, from 2013-01-03 to 2026-12-18 |
| Tradable sessions | 3,452 |
| Left out | 115 holidays and early closes, 17 days the vendor marks degraded, 2 market closures (2018-12-05, 2025-01-09), plus sessions with no usable prior day |

**Not in the archive:** MNQ, trades, quotes, order book. So spread, queue position, partial fills and MNQ fills cannot be measured.

- **Contracts.** Symbols repeat every ten years (`NQH3` is 2013 and 2023), so contracts are keyed by instrument id.
- **Rolls.** The system trades whichever contract had the most volume the day before. 56 rolls.
- **Prices.** Trades use real contract prices. Prior-day levels come from the same contract. A ratio adjustment is used inside multi-day indicators only.
- **Time.** Bars are placed on a Chicago clock, so daylight saving needs no later handling.

## Fills

| Situation | Treatment |
|---|---|
| Market order | Next bar's open, plus slippage |
| Stop order | The worse of its price and the bar's open, plus slippage |
| Limit order | Only if price trades a tick through it. No price improvement |
| Stop and target in one bar | The stop came first |
| Target on the bar of a stop entry | Not credited |
| Market halted | No signal, no fill |

Slippage per side on MNQ at 28,000 is 1.0 point baseline, 2.25 adverse and 4.25 severe. Commission is Lucid's $0.50 per side. Adverse and severe add an assumed $0.37 exchange fee.

Partial fills are not modelled, because bars carry no depth. At 20 MNQ or fewer that matters little.

## Test design

| Period | Use |
|---|---|
| 2013-2018, 2019-2022 | Every setting is run and logged |
| 2017-2022 | Walk-forward: each year uses the setting that did best over the four years before it |
| 2023-01 to 2026-12-18 | Holdout. **Still sealed**, and since round 3 no longer in the research data file |

Gates, budget and seeds are in [`configs/protocol.yaml`](../configs/protocol.yaml), committed before the first real-data run. The research code loads a copy of the data that ends in 2022.

Selection bias is handled in two ways. The deflated Sharpe ratio counts all 110 settings. A bootstrap test (Hansen-style SPA) asks how often the best of all of them would look this good by luck.

**Round 2** keeps the same gates ([`protocol_v2.yaml`](../configs/protocol_v2.yaml)). It counts 391 trials: 110 from round 1, 183 new settings and 98 exploratory statistics. The account gates must also be met before the holdout can be opened.

## Account simulation

Each strategy's out-of-sample days are resampled in five-day blocks into 4,000 evaluations of up to 250 days. Lucid's rules and the risk manager apply to every trade. Trades are rescaled to an index of 28,000, so contract size bites as it would today.

An account with under $250 of room, or 40 sessions without an affordable trade, counts as failed.

The no-edge control uses the same trades with the average gross profit removed.

## Checks on the code

- Two simulators, a fast one and an event-driven one, agree on all 39,670 trades compared on real data.
- The account Monte Carlo matches a separate rule-by-rule account model.
- Erasing the future never changes a past signal. A planted cheating strategy is caught.
- Paper trading bar by bar gives the same trades as the backtest, including after a restart mid-trade.

## Known weak points

1. **The deflated Sharpe gate is severe.** It treats 110 related settings as independent and compares trend rules with losing fades. It is not the only obstacle: the SPA test and the simulated pass rates point the same way.
2. **Slippage is assumed.** Real quotes could move results either way.
3. **Published strategies have seen some of this history.** Their authors chose them on samples that overlap 2013-2022, and in part the holdout.
4. **Pass-rate intervals cover simulation noise only.**
5. **The random-direction control has no indicator exits**, so it is a looser match for strategies that use them.
6. **The holdout is one stretch of history**, mostly a rising market.
7. **Early bars may be imperfect.** Databento lists an open issue: before 20 November 2015, some bars can include system-priced spread trades.
