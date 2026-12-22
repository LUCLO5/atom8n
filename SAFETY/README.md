# SAFETY

The owner's protected strategies. **Protected does not mean proven.** None has passed the luck tests or an independent test.

| Slot | Strategy | Setting | Locked |
|--:|---|---|---|
| 1 | [Trend committee](trend_committee_original/README.md) | All five votes at 9:30 CT, no target | 2026-12-22 |
| 2 | [Trend committee, capped winners](trend_committee_capped_2r/README.md) | Same entry, 2R target | 2026-12-22 |
| 3 | [Multi-horizon](multi_horizon_original/README.md) | Three signs agree at 10:00 CT, no target | 2026-12-22 |
| 4 | [Moving-average trend 8/55](moving_average_8_55/README.md) | 8 and 55 bars, 0.25 ATR trailing stop | 2026-12-22 |

Slot 4 was selected using 2019-2022 data. Its luck tests had not been run when it was locked; they were completed later in [EXP-508](../research/results/EXP-508.md), and it failed eligibility.

Each folder carries its own copy of the code, account rules and costs, so changes elsewhere cannot reach it.

- **Check:** `atom8n vault verify`, or add `--data` to rebuild every trade. A failed check stops research.
- **Change:** no command can. It takes the owner's instruction, a new `LOCK.json` and a new pin in `src/atom8n/vault/safety.py`.
- **Rankings do not matter here.** A strategy can fall out of the top 10% and stay.
