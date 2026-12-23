# Stage 1: paper screen

2026-12-22. Approved scope: at most eight materially different ideas, public literature only. No market data, simulation, code, spending or contact. **An idea that passes is only eligible to be considered for stage 2. It is not a candidate, a champion or evidence for decision E.**

Sections 1 and 2 were committed before any evidence was looked up for this screen. The author knew the broad literature beforehand, so the list is informed, not blind.

## 1. Criteria, fixed first

| # | Criterion | Pass | Hard fail |
|--:|---|---|---|
| 1 | **Different** | Another market, time of day or source of profit than the four existing NQ morning trend rules | Same signal on the same market |
| 2 | **Rationale** | Names who pays, why, and why it should last | A pattern with no reason |
| 3 | **Evidence** | A public paper by others, on the same or closely related futures, with results after costs or on data after the discovery | Later evidence shows it has gone |
| 4 | **Strength** | Adjusted yearly Sharpe of at least 2.2 at $125 or less at risk a trade, or 2.6 otherwise | Adjusted Sharpe clearly below 2.2 |
| 5 | **Speed** | Enough independent trades for a payout in about 60 sessions, or a stated reason to accept longer | Too few trades a year to test in five years |
| 6 | **Rules** | Held only between 17:00 and 15:45 CT, on products Lucid allows, one direction, no banned hedging | Needs to be held past 15:45 CT, or a banned position |
| 7 | **Execution** | Works on one-minute decisions at retail speed, with an average trade worth at least three times its costs on one micro contract | Needs speed or costs a retail trader cannot get |

**Adjusting published Sharpe ratios.** Multiply by 0.50 if the evidence is all from before publication, or by 0.75 if a meaningful part is later or from a separate sample. If costs are left out, the figure is an upper limit. The halving follows [McLean and Pontiff](https://doi.org/10.1111/jofi.12365), who found that published stock-return predictors weakened by more than half after publication.

**Verdicts**

- **Reject:** any hard fail.
- **Insufficient evidence:** no hard fail, but criterion 3, 4, 5 or 7 cannot be judged from public sources.
- **Eligible for the next gate:** all seven pass.

If nothing is eligible, the recommendation is no-go, not a longer list.

## 2. The eight ideas, fixed first

1. **Overnight drift** in equity index futures, around the European open.
2. **Announcement drift** before Fed decisions and major US economic releases.
3. **Last half-hour momentum** across several futures markets, driven by hedging.
4. **Treasury auction cycle** in Treasury futures.
5. **Currency time-of-day patterns** around local hours and the London fix.
6. **Commodity index roll** pressure in commodity calendar spreads.
7. **Short-term reversal** from supplying liquidity in index futures.
8. **Bitcoin intraday momentum** in micro bitcoin futures.

No idea may be swapped, split or added.

---

*Sections 1 and 2 above are unchanged since commit `acaae90`. Everything below was added after the research.*

## 3. Result

**No idea qualifies. Recommendation: no-go.** All eight are rejected. The strongest, last half-hour momentum, reaches an adjusted Sharpe of at most 1.45 before any costs, against the 2.2 required. No replacement ideas are proposed.

| # | Idea | Best published Sharpe | Adjusted | Hard fails | Verdict |
|--:|---|--:|--:|---|---|
| 1 | Overnight drift | 1.6 | 0.8 | 3, 4 | **Reject** |
| 2 | Announcement drift | 1.1 | 0.55 | 3, 4, 5 | **Reject** |
| 3 | Last half-hour momentum | 0.87 to 1.73 by asset class, before costs | At most 1.45 for all four together | 4 | **Reject** |
| 4 | Treasury auction cycle | 1.56 before costs; 0.95 after costs at another holding period | 0.78 at most | 4, and 6 as published | **Reject** |
| 5 | Currency patterns | Up to 1.03 at half the quoted spread | 0.52 | 4 | **Reject** |
| 6 | Commodity index roll | 4.39 | 2.19 | 3, 4, 6 | **Reject** |
| 7 | Short-term reversal | 4.3, median high-frequency firm | Not applicable | 6, 7 | **Reject** |
| 8 | Bitcoin intraday momentum | 1.72 before costs | 0.86 | 4, 7 | **Reject** |

Published results are other people's backtests or records. None is validation of anything here. Every adjusted figure uses the 0.50 factor fixed in section 1.

## 4. The ideas

### 1. Overnight drift

- **Rationale:** dealers absorb one-sided orders at the US close, hold them overnight, and are paid when European buyers arrive. Different from the four: long only, around 2 to 3 a.m. New York time, not a morning trend.
- **Evidence:** a Fed paper found large returns at the European open in S&P futures from 1998 to 2020 ([Boyarchenko and others](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf)). A second study gives a Sharpe of 1.6 for the four hours around it, still high after costs ([market return around the clock](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/abs/market-return-around-the-clock-a-puzzle/089E33AC0B4D3B9A02CBA31EDF6505B3)).
- **Against:** the first authors report that it has averaged close to zero since 2021 ([The Disappearing Overnight Drift](https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/)).
- **Transfer:** same futures, allowed hours, one trade a day. Transfer is not the problem; the effect is.
- **Payout and loss:** no current edge to cover costs.

### 2. Announcement drift

- **Rationale:** investors are paid for holding risk before scheduled news, or informed traders move prices early.
- **Evidence:** buying the index in the 24 hours before Fed decisions gave a Sharpe above 1.1 ([Lucca and Moench](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr512.html)). Prices also drift before some economic releases ([Kurov and others](https://www.skidmore.edu/economics/documents/KSSW2017-PriceDriftBeforeUSMacroeconomicNews.pdf)).
- **Against:** the Fed drift essentially disappeared after 2015 ([Kurov, Wolfe and Gilbert](https://papers.ssrn.com/author=3571041)). The drift before releases follows news not yet public, so the direction cannot be known without that information.
- **Transfer:** same futures. A 24-hour hold crosses the 15:45 CT close.
- **Payout and loss:** eight Fed decisions a year is far too few.

### 3. Last half-hour momentum

- **Rationale:** option dealers and leveraged funds must trade in the direction of the day's move near the close. Different from the four: end of day, several markets, driven by hedging.
- **Evidence:** the last 30 minutes follow the rest of the day across more than 60 futures from 1974 to May 2020. Sharpe ratios are 1.73 for equity indices, 1.62 for bonds, 1.42 for commodities and 0.87 for currencies ([Baltussen and others, Table 6](https://academicweb.nd.edu/~zda/intramom.pdf)).
- **Against:** the tables leave costs out. The authors say only that S&P futures stay positive after one tick. For a related version that uses the overnight return, a later paper finds the effect gone out of sample ([Rosa 2022](https://ideas.repec.org/a/wly/jfutmk/v42y2022i12p2218-2234.html)).
- **Best case:** if all four groups were unrelated and mixed perfectly, their combined Sharpe would be 2.9, or **1.45 adjusted**, before costs. Even the kinder 0.75 factor gives 2.17, still short.
- **Transfer:** partial. The study's groups include many contracts that may not be available at Lucid or have no micro version.
- **Payout and loss:** the edge per half hour is small, so costs matter more than usual. Losses would cluster on days when several markets reverse together.

### 4. Treasury auction cycle

- **Rationale:** dealers make room for new bonds before an auction and sell them on afterwards. Different from the four: another market and a known calendar.
- **Evidence:** a long-short trade around 2-year auctions peaks at a Sharpe of 1.56 in 1998-2008, and earns 0.95 after costs at a 10-day hold ([Lou, Yan and Zhang, Table V](https://www.fmg.ac.uk/sites/default/files/publications/DP684.pdf)). A Fed study confirms an intraday version from 1991 to 2024 ([Fleming, Liu and Nguyen](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf)).
- **Against:** the intraday effect fell from 1.32 to 0.56 basis points of yield after 2014. No Sharpe or trading result was found for it.
- **Transfer:** the published trade holds for days and uses cash bonds on both sides. At a one-day hold its Sharpe is 0.34 or lower.
- **Payout and loss:** about 51 auctions a year, or 12 in 60 sessions, is too slow.

### 5. Currency time-of-day patterns

- **Rationale:** banks sell dollars to clients at the daily benchmark fixes and hedge beforehand. Different from the four: another market and a two-way daily pattern.
- **Evidence:** reversals around the fixes are strong over 1999-2019 before costs ([Krohn, Mueller and Whelan](https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf)).
- **Against:** at half the quoted spread, the paper gives Sharpe ratios of 0.12 to 1.03. At the full spread, the Tokyo trade loses money. The Tokyo reversal was also smaller in 2014-2019.
- **Transfer:** uncertain. The pattern appears in futures, but the authors did not test a futures strategy with costs. Futures spreads may be narrower than the quotes they used.
- **Payout and loss:** the edge is about the size of the cost.

### 6. Commodity index roll

- **Rationale:** index funds must sell one month and buy the next on known days. Different from the four: another market and forced trading.
- **Evidence:** Sharpe ratios up to 4.39 from 2000 to March 2010 ([Mou](https://papers.ssrn.com/abstract=1716841)).
- **Against:** later work finds that roll costs have declined, mainly because electronic trading brought more liquidity ([Irwin, Sanders and Yan](https://econpapers.repec.org/RePEc:wly:apecpp:v:45:y:2023:i:2:p:1025-1050)).
- **Transfer:** no. It holds a long and a short position for 5 to 10 business days, past the daily close.
- **Payout and loss:** cannot be held under the account rules.

### 7. Short-term reversal

- **Rationale:** traders who supply liquidity are paid for taking the other side. Different from the four: it trades against moves, not with them.
- **Evidence:** the median high-frequency firm in S&P futures had a Sharpe of 4.3 ([Baron, Brogaard and Kirilenko](https://www.cftc.gov/idc/groups/public/@economicanalysis/documents/file/oce_riskandreturn0414.pdf)).
- **Against:** the same study ties the profits to speed.
- **Transfer:** no. Lucid bans high-frequency trading, and one-minute decisions cannot compete.
- **Payout and loss:** without speed, the trader is the one being picked off.

### 8. Bitcoin intraday momentum

- **Rationale:** thin liquidity makes early moves carry into the last half hour. Different from the four: another market.
- **Evidence:** a Sharpe of 1.72 for 2013-2020 on exchange prices ([Shen, Urquhart and Wang, Table 5](https://reading-9.eprints-hosting.org/100181/3/21Sep2021Bitcoin%20Intraday%20Time-Series%20Momentum.R2.pdf)).
- **Against:** costs are left out. The trades break even at 3 to 10 basis points, and one exchange the paper cites charges 25.
- **Transfer:** weak. The data are from spot exchanges, not futures, and whether Lucid allows the contract was not checked.
- **Payout and loss:** large daily swings against a $2,000 limit.

## 5. Does decision E's open time limit matter?

**Not to these verdicts.** A longer watch lowers the bar: about 1.8 at half the dollar risk over ten years. No idea that could be held under the account rules reaches it. The choice of time limit, B, C, the registration cap and the choice of inputs all stay open.

## 6. Limits of this screen

- Twenty web lookups. Most papers were read as extracts, some cut off, and not checked line by line.
- The adjustment factors come from stock-return studies and are a judgement for futures.
- Eight ideas are not every idea. This shows that well-known public effects fall short, not that nothing could work.
- Published Sharpe ratios are for diversified or large-scale trading. One micro contract would usually do worse.

## 7. Disclosure: sealed period

Two public results touched dates inside the sealed 2023-2026 holdout. No prices or trades were opened.

- The Fed article for idea 1 gives an average for US index futures around the European open from 2021 to 2025. Its text says the earlier pattern also held in NQ.
- A search returned the abstract of a 2026 preprint testing intraday signals on MNQ from 2021 to 2025 (arXiv 2605.04004). The paper was not opened. Its title calls it a falsification study. The holdout log already records this abstract as seen once before.

Neither concerns the four existing strategies' results. **Proposed, needs approval:** add one line to the holdout log recording this.

## 8. Recommendation

1. **No-go** on the search as approved. No stage 2 scope is proposed, because nothing qualified.
2. **No change to the research budget is requested.** More ideas from the same literature would probably fall short for the same reasons: weaker after publication, small against retail costs, or barred by the daily close.
3. Reopen only on the conditions in section 4 of the [decision packet](DECISION_PACKET.md).
