# atom8n

A research, backtesting and paper-trading system for NQ and MNQ futures under the LucidPro 50K rules. It is built to reject strategies that only look good.

> **Current result: NO VALIDATED STRATEGY.** 69 strategies and 293 settings were tested on NQ data from 2013 to 2022. None cleared the pre-set gates. Live trading is disabled.

| | |
|---|---|
| [New strategy research](reports/NEW_STRATEGY_RESEARCH.md) | Round 2: 46 new strategies and the closest candidate |
| [Strategy comparison](reports/STRATEGY_COMPARISON.md) | All 69 side by side |
| [Data requirements](reports/DATA_REQUIREMENTS.md) | What extra data would and would not settle |
| [Research state](RESEARCH_STATE.md) | Where things stand and how to resume |
| [Round 1 report](reports/REPORT.md) | The first 23 strategies in detail |

![Overview of round 2](reports/figures_v2/overview.png)

## What the research says

- **Trend rules did better than fades** in both rounds. Most mean-reversion rules lost money.
- **One candidate stands out.** The trend committee made money in all six out-of-sample years. It still fails the correction for 391 trials and the account gates, and ten trades made almost half its profit.
- **Position size is the harder problem.** With NQ near 28,000, a typical stop on one MNQ is $120 to $730. The account has $2,000 of room. One NQ is ten times that.
- **With the risk manager's sizing, the best simulated pass rate is 43%.** The gate is 60%.

## Install

Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --extra dev --locked
source .venv/bin/activate      # Windows: .venv\Scripts\activate
cp .env.example .env           # optional; variables are read from your shell environment
```

## Commands

```bash
atom8n ingest --archive /path/to/GLBX-20261220-GWAL7SGEEV.zip   # import data
pytest                                                            # run tests
atom8n rules                                                      # account rules and open questions
atom8n strategies                                                 # list strategies
atom8n backtest --strategy ma_trend --costs adverse               # one historical path
atom8n research run --protocol 2 --jobs 2                         # run or resume research (1 = first round)
atom8n research status --protocol 2
atom8n report --protocol 2                                        # rebuild reports
atom8n paper replay --strategy orb --start 2022-11-01 --end 2022-11-30
atom8n kill                                                       # stop paper trading
atom8n live --strategy orb                                        # lists what blocks live use, then refuses
python scripts/crosscheck_real.py 2                               # compare the two simulators on real data
python scripts/deep_dive.py trend_vote                            # stress one strategy
```

## Reproduce the published results

```bash
rm -rf data research/*.jsonl reports/results*   # start clean; the committed ledger stays in git history
atom8n ingest --archive /path/to/GLBX-20261220-GWAL7SGEEV.zip
atom8n research run --protocol 1 --jobs 2 && atom8n research run --protocol 2 --jobs 2
python scripts/deep_dive.py trend_vote
atom8n report --protocol 1 && atom8n report --protocol 2
```

About 15 minutes on two cores. Seeds are fixed, so numbers match.

## Documents

| | |
|---|---|
| [Account rules](docs/RULES.md) | Every rule, its official source, and what is unverified |
| [Method](docs/METHOD.md) | Data, fills, gates, holdout, and known weak points |
| [Round 1 strategies](docs/STRATEGIES.md) | Rules, sources and evidence for the first 23 |
| [Round 2 registry](research/registry_v2.json) | The 46 hypotheses, rules and grids as registered |
| [Paper trading](docs/PAPER_TRADING.md) | Setup, safety controls and recovery |
| [Architecture](docs/ARCHITECTURE.md) | Modules and how an order flows |
| [Amendments](docs/AMENDMENTS.md) | What changed after results were seen |
| [Licensing](docs/LICENSING.md) | Draft commercial license |

## License and risk

Proprietary. See the [draft license](LICENSE), which needs legal review. This is a research tool, not investment advice. Futures trading can lose more than you deposit, and simulated results do not predict real ones.
