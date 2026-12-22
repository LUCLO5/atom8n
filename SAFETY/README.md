# SAFETY

The owner's three protected strategies, locked on 2026-12-22. **Protected does not mean proven.** None has passed the luck tests or an independent test.

| Strategy | Setting |
|---|---|
| [Trend committee](trend_committee_original/README.md) | All five votes at 9:30 CT, no target |
| [Trend committee, capped winners](trend_committee_capped_2r/README.md) | Same entry, 2R target |
| [Multi-horizon](multi_horizon_original/README.md) | Three signs agree at 10:00 CT, no target |

Each folder carries its own copy of the code, account rules and costs, so changes elsewhere cannot reach it.

- **Check:** `atom8n vault verify`, or add `--data` to rebuild every trade. A failed check stops research.
- **Change:** no command can. It takes the owner's instruction, a new `LOCK.json` and a new pin in `src/atom8n/vault/safety.py`.
- **Rankings do not matter here.** A strategy can fall out of the top 10% and stay.
