# Protocol amendments

`configs/protocol.yaml` was committed before any real-data result (commit `a660b85`) and has not changed.
Anything that altered how it is applied is listed here.

| # | Date | Seen first? | Change | Direction |
|---|---|---|---|---|
| 1 | 2026-12-21 | Yes, after the first pre-holdout verdicts. The holdout was sealed. | An evaluation account that the risk manager will no longer trade (less than $250 of room, or no trade it can afford for 40 sessions) now counts as a failure. Before, it was "unresolved" and every strategy showed a 0% failure rate. | Stricter. No threshold moved. No verdict changed. |
| 2 | 2026-12-21 | Yes, same stage. | Checking the two simulators against each other on real data exposed 3 trades (of 15,782) that the fast path opened during the 9 and 16 March 2020 circuit-breaker halts. Signals now need a printed bar at decision time. All 110 trials were re-run as simulator version 2; version 1 rows remain in the ledger. | Bug fix. No verdict changed. |
