# atom8n

A research, backtesting and paper-trading system for NQ and MNQ futures under the LucidPro 50K rules. It is built to reject strategies that only look good.

> **Current result: NO VALIDATED STRATEGY.** 23 strategies and 110 settings were tested on NQ data from 2013 to 2022. None cleared the pre-set gates. Live trading is disabled.

See the [strategy comparison](reports/REPORT.md) and [current research state](RESEARCH_STATE.md).

![Overview](reports/figures/overview.png)

## What the research says

- **Trend rules did better than fades.** Six trend and momentum rules made money after costs, with intervals above zero. Mean-reversion rules lost.
- **The best results are what you would expect from testing 110 settings.** No strategy survives the correction for that.
- **Position size is the harder problem.** With NQ near 28,000, a typical stop on one MNQ is $120 to $730. The account has $2,000 of room. One NQ is ten times that.
- **Taken at face value, the best simulated pass rate is 29%.** The same trades with the edge removed pass 17% of the time.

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
atom8n research run                                               # run or resume research
atom8n research status
atom8n report                                                     # rebuild reports
atom8n paper replay --strategy orb --start 2022-11-01 --end 2022-11-30
atom8n kill                                                       # stop paper trading
atom8n live --strategy orb                                        # lists what blocks live use, then refuses
python scripts/crosscheck_real.py                                 # compare the two simulators on real data
```

## Reproduce the published results

```bash
rm -rf data research/*.jsonl reports/results    # start clean; the committed ledger stays in git history
atom8n ingest --archive /path/to/GLBX-20261220-GWAL7SGEEV.zip
atom8n research run && atom8n report
```

About five minutes on two cores. Seeds are fixed, so numbers match.

## Documents

| | |
|---|---|
| [Account rules](docs/RULES.md) | Every rule, its official source, and what is unverified |
| [Method](docs/METHOD.md) | Data, fills, gates, holdout, and known weak points |
| [Strategies](docs/STRATEGIES.md) | Rules, sources and evidence for each strategy |
| [Paper trading](docs/PAPER_TRADING.md) | Setup, safety controls and recovery |
| [Architecture](docs/ARCHITECTURE.md) | Modules and how an order flows |
| [Amendments](docs/AMENDMENTS.md) | What changed after results were seen |
| [Licensing](docs/LICENSING.md) | Draft commercial license |

## License and risk

Proprietary. See the [draft license](LICENSE), which needs legal review. This is a research tool, not investment advice. Futures trading can lose more than you deposit, and simulated results do not predict real ones.
