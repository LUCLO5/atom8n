# Plan: SAFETY, the research vault and bounded rounds

Written on 2026-12-22, before any code changed. Starting point: `feat/payout-research-v3` at `7731590`, clean tree.

## What was there

| Area | State found |
|---|---|
| Strategies | 81 in three libraries, plus one yearly book. 341 settings |
| Trials | 439 counted: 341 settings and 98 exploratory looks |
| Verdicts | 78 FAIL, 4 INSUFFICIENT_DATA, 0 eligible |
| Payout results | 504 account tests: 84 entries, 2 accounts, 3 sizes |
| Data | NQ one-minute bars, 2013 to 2022, on disk. 2023 to 2026 is sealed and not in the file |
| Frozen test | EXP-401, waiting for 2010-2012 data. Not run |

**Every year from 2013 to 2022 has influenced strategy choice.** There is no clean validation period on disk.

## Gaps found

1. **No single leaderboard.** Three written rules gave three different third places.
2. **Registration hashes one function only.** A change to a helper or a cost file would not be noticed.
3. **Payout intervals are too narrow.** They reflect 4,000 simulated accounts, not 1,486 real days.
4. **Account drawdown was not saved** in round 3.
5. **EXP-309's results mix two settings:** 1.5R in 2017 and 2R after. The frozen rule is 2R.
6. **Account sizes were not counted as trials.** Each strategy was looked at in three sizes on two accounts.

## Top three

| Slot | Strategy | Why |
|---|---|---|
| 1 | Trend committee | First under every rule |
| 2 | Trend committee, capped winners | Second under every rule |
| 3 | Multi-horizon | Third by net profit. The other rules gave the moving-average trend and the hourly committee, so **the owner chose** on 2026-12-22 |

## Order of work

1. Copy each strategy with all the code and settings it runs on. Prove it reproduces the saved trades. Lock it.
2. Vault: candidates, ranking, top 10%, archive, champions, lineage.
3. Trial count that can only rise. Dataset registry that only moves from unseen to consumed.
4. One command for one bounded round. Dashboard.
5. Tests, documentation, push.

Existing code is reused: the simulators, gates, payout model, ledger, registration check and seal stay as they are. No new strategy experiment is run.
