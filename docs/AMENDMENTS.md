# Protocol amendments

`configs/protocol.yaml` was committed before any real-data result (commit `a660b85`) and `configs/protocol_v2.yaml` before any round 2 result (commit `178dcc9`). Neither has changed.
Anything that altered how it is applied is listed here.

| # | Date | Seen first? | Change | Direction |
|---|---|---|---|---|
| 1 | 2026-12-21 | Yes, after the first pre-holdout verdicts. The holdout was sealed. | An evaluation account that the risk manager will no longer trade (less than $250 of room, or no trade it can afford for 40 sessions) now counts as a failure. Before, it was "unresolved" and every strategy showed a 0% failure rate. | Stricter. No threshold moved. No verdict changed. |
| 2 | 2026-12-21 | Yes, same stage. | Checking the two simulators against each other on real data exposed 3 trades (of 15,782) that the fast path opened during the 9 and 16 March 2020 circuit-breaker halts. Signals now need a printed bar at decision time. All 110 trials were re-run as simulator version 2; version 1 rows remain in the ledger. | Bug fix. No verdict changed. |
| 3 | 2026-12-21 | Yes, after the first v2 verdicts. The holdout was sealed. | The real-data cross-check showed that the fast path exited `post_close_drift` at the last price before CME's 15:15-15:30 CT halt (in force until 2021), which nobody could trade. Exits during a halt now wait for the next print. Outside that strategy, 5 v1 trades and 8 v2 trades changed. Both generations were re-run as simulator version 3. | Bug fix. No verdict changed. |

**Erratum.** `protocol_v2.yaml` says four ideas came from the 2013-2018 exploration. It was five: `overnight_fade` drew on it too. All 98 exploratory statistics were counted, so the correction is unaffected.
