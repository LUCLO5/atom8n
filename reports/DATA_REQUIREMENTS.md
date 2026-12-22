# Data requirements

**Short answer:** only one purchase is justified now, and it is small. Buy more history, not finer data.

| Priority | Data | What it settles |
|--:|---|---|
| 1 | NQ one-minute bars, 6 June 2010 to 31 December 2012 | A first unseen test of the trend committee, without spending the holdout |
| 2 | MNQ one-minute bars, May 2019 on | Whether MNQ trades where NQ does. Needed before any strategy can be marked PASS for MNQ |
| 3 | MNQ and NQ top-of-book quotes, a few sample weeks | Real spread and slippage, to replace the assumed costs |
| Not now | One-second bars, trades, market depth | Nothing that is currently close to passing depends on them |

## 1. Older NQ bars

- **Question:** does the frozen trend committee rule (5 votes, 9:30 CT) make money on days nobody here has looked at?
- **Why it is worth it:** about 650 sessions and perhaps 200 trades. That can count against the rule clearly. It can only support it weakly.
- **Limits:** a calmer market than today's, and an older CME feed. Databento reports that some bars before 20 November 2015 include system-priced spread trades. This also touches our 2013-2015 data.
- **Order:** dataset `GLBX.MDP3`, schema `ohlcv-1m`, symbol `NQ.FUT` (parent), CSV with zstd. Coverage starts 6 June 2010 ([Databento](https://databento.com/blog/CME-history-extended-to-2010)). Check the quoted price before you buy.

## 2. MNQ bars

- **Question:** how far do MNQ fills differ from NQ? The lead earns 35 points a trade before costs, and we assume 2.5 points of cost. Even severe costs leave it positive.
- **So** this data is needed to certify a strategy, not to rescue one.

## 3. Quotes

- **Question:** what is the real spread at 9:30 CT and when stops trigger?
- **Matters most for** strategies that trade often for small gains. Those already fail at assumed costs.

## Finer bars

One-minute bars hide the order of events inside a minute. We always assume the worst order. The trades this can affect are those that close in the bar they opened:

| Strategy | Closed in entry bar | Result |
|---|--:|--:|

For the lead it is 0.2%. One-second bars would be worth buying only if a strategy with a high share came close to passing.

## Strategies that could not be judged

ATR-extreme retrace, Inside-day and NR4 breakout, Double top or bottom level. Each trades too rarely to reach 200 out-of-sample trades. More years would help. Finer bars would not.
