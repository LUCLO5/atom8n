"""Write docs/STRATEGIES.md from the library and the saved verdicts."""

import json
from pathlib import Path

from atom8n.strategies import LIBRARY

ROOT = Path(__file__).resolve().parents[1]
# entry | exit and risk | when it should work | outside evidence
RULES = {
    "orb": ("Buy stop one tick above and sell stop one tick below the first 5, 15 or 30 minutes. First fill cancels the other. Orders expire 13:00 CT.", "Stop at the far side or middle of the range. Exit at 2R or 14:59 CT.", "Directional, volatile days.", "For: Holmberg et al. (2013) on crude oil. Against: an [independent replication](https://www.mql5.com/en/blogs/post/776235) of a related rule on index CFDs reports net zero after costs."),
    "orb_candle": ("At the close of the first 5 or 15-minute candle, enter in its direction at the next open.", "Stop at the candle's other end. Target 3R or 10R, else 14:59 CT.", "Days with an opening imbalance.", "For: the paper's QQQ results for 2016-2023, with no slippage. Against: the same independent replication, net zero after costs."),
    "orb_vol": ("As opening range breakout, only when range / ATR is below (narrow) or above (wide) a cut-off.", "Stop at the far side. Exit 14:59 CT.", "Expansion after contraction.", "For: Lundstrom's thesis finds ORB returns depend on volatility. No NQ-specific evidence found."),
    "noise_area": ("Every half hour, enter when price is beyond open (or prior close) times 1 +/- the 14-day average move for that time of day.", "Leave when a half-hour check is back inside the band or VWAP. Hard stop 0.5 or 1.0 ATR.", "Trending days. Weak in quiet markets.", "For: the authors report a Sharpe of 1.33 on SPY, 2007 to early 2024. That sample overlaps ours, so it is not independent."),
    "vwap_reversion": ("Fade a 5-minute close 2 or 2.5 volume-weighted deviations from VWAP.", "Target VWAP. Stop 1 or 2 more deviations.", "Range days.", "No strong public evidence found."),
    "vwap_trend": ("Enter when a 15 or 30-minute bar closes on the other side of VWAP.", "Leave on a close back through. Stop 0.35 ATR.", "Trending days.", "For: practitioner paper on QQQ. Not independently verified here."),
    "ma_trend": ("Cross of 8/13 and 34/55-period averages on 15-minute bars.", "Trailing stop of 0.25 or 0.5 ATR. Exit 14:59 CT.", "Multi-hour trends.", "No single study relied on."),
    "donchian": ("15-minute close beyond the prior 13, 26 or 52-bar high or low.", "Trailing stop of 0.25 or 0.5 ATR. Exit 14:59 CT.", "Breakout markets.", "Long-horizon trend following is well documented. The intraday version is not."),
    "atr_momentum": ("Stop orders 0.3 or 0.5 ATR from the cash open.", "Stop 0.25 or 0.4 ATR. Exit 14:59 CT.", "High-volatility days.", "Close to the volatility breakout in Holmberg et al. (2013)."),
    "bollinger_reversion": ("Fade a 5 or 15-minute close 2 or 2.5 deviations from its 20-bar mean.", "Target the mean. Stop 1.5 more deviations.", "Quiet range days.", "No strong public evidence found."),
    "squeeze": ("Day after the narrowest range of 4 or 7 sessions: break of the first 15 or 30 minutes.", "Stop at the far side. Exit 14:59 CT.", "Expansion after compression.", "Crabel's book. Few modern out-of-sample tests found."),
    "prior_day_break": ("Stop orders one tick beyond yesterday's cash high and low, if the first 5 or 15 minutes stay inside.", "Stop 0.25 ATR. Exit at 2R or 14:59 CT.", "Trend days.", "Folklore. No strong evidence found."),
    "prior_day_reject": ("Bar trades beyond yesterday's extreme and closes back inside: fade it.", "Stop just past the bar. Target 1.5R or 3R.", "Range days.", "Folklore. No strong evidence found."),
    "overnight_break": ("Stop orders beyond the overnight high and low, if the first 5 or 15 minutes stay inside.", "Stop 0.25 or 0.4 ATR. Exit 14:59 CT.", "News-driven mornings.", "Folklore. No strong evidence found."),
    "opening_drive": ("After 30 or 60 minutes, enter if the move exceeds 0.15 or 0.3 ATR and closes in the outer quarter of its range.", "Stop 0.35 ATR. Exit 14:59 CT.", "Trend days.", "Related to intraday momentum studies."),
    "pullback": ("With 9 over 34-period average and price above VWAP, buy the first close back over the 9-period average. Mirror for shorts.", "Stop 0.15 or 0.25 ATR. Target 2R.", "Steady trends.", "No strong evidence found."),
    "regime_adaptive": ("If ATR is above 1.0 or 1.2 times its 100-day median, follow the first hour. Otherwise fade VWAP stretches.", "As the two parent rules.", "Meant to cover both regimes.", "Original. No outside evidence."),
    "last_half_hour": ("At 14:30 CT, enter in the direction of the move from the prior close to 9:00 CT. Option: the 14:00 to 14:30 move must agree.", "Stop 0.3 ATR. Exit 14:59 CT.", "Volatile days.", "For: JFE 2018 on SPY, 1993-2013. Against: it lost money here in 2017-2022."),
    "overnight_drift": ("Buy at 1:00 CT (or 23:00 CT the evening before). Option: only after a down day.", "Stop 0.4 ATR. Exit 2:00 or 2:30 CT.", "After sell-offs.", "For: RFS 2023. Against: the authors' [July 2026 update](https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/) finds flat returns in 2021-25."),
    "gap": ("Gap over 0.2 or 0.4 ATR. At 8:45 CT, follow or fade it if the first 15 minutes agree.", "Stop 0.3 ATR. Fade targets the prior close. Exit 14:59 CT.", "Event mornings.", "Original. No outside evidence."),
    "trend_aligned_orb": ("30-minute breakout only on the side of the 20 or 50-day average. Option: longs only.", "Stop at the far side. Exit 14:59 CT.", "Persistent daily trends.", "Original. No outside evidence."),
    "multi_horizon": ("At 10:00 or 11:00 CT, enter when the gap, the move since the open and the VWAP side all agree.", "Stop 0.25 or 0.4 ATR. Exit 14:59 CT.", "Trend days.", "Original. Related to intraday momentum studies."),
    "lunch_break": ("Break of the 11:00 to 13:00 CT range if it is under 0.25 or 0.5 ATR.", "Stop at the far side. Exit at 2R or 14:59 CT.", "Afternoon trends.", "Original. No outside evidence."),
}
LINKS = {
    "SSRN 4416622": "https://papers.ssrn.com/abstract=4416622", "SFI 24-97": "https://ideas.repec.org/p/chf/rpseri/rp2497.html",
    "JFE 129(2)": "https://doi.org/10.1016/j.jfineco.2018.05.009", "RFS 36(9)": "http://hdl.handle.net/10.1093/rfs/hhad020",
    "FRL 10(1)": "https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html",
}
out = ["# Strategy library", "", "Generated by `scripts/build_strategy_docs.py`. Results: [REPORT.md](../reports/REPORT.md).", "",
       "Shared rules: one position at a time, a protective stop on every trade, flat by 15:40 CT at the latest, size set by the risk manager. "
       "No averaging down, no martingale. ATR is the 14-day average true range of the cash session. All times are Chicago.", "",
       "The published papers trade ETFs or stocks on their own samples. Nothing here claims to reproduce a firm's private strategy.", ""]
for s in LIBRARY:
    e, x, reg, ev = RULES[s.name]
    r = json.loads((ROOT / "reports" / "results" / f"{s.name}.json").read_text())
    m = r["oos"]
    src = s.source + "".join(f" ([link]({u}))" for k, u in LINKS.items() if k in s.source)
    out += [f"## {s.title}", "", f"`{s.name}`, {s.origin}, at most {s.max_trades} trade(s) a day, {len(s.configs())} settings: `{json.dumps(s.grid)}`", "",
            f"- **Source:** {src}", f"- **Why it might work:** {s.rationale}", f"- **Entry:** {e}", f"- **Exit and risk:** {x}",
            f"- **Suited to:** {reg}", f"- **Differences from the source:** {s.adaptation or ('Not applicable.' if s.origin == 'original' else 'NQ futures, small fixed grid, account-aware sizing.')}",
            f"- **Outside evidence:** {ev}",
            f"- **Our result:** {r['status']}. {m['mean_r']:+.3f}R per trade over {m['trades']} out-of-sample trades (95% CI {m['ci95'][0]:+.3f} to {m['ci95'][1]:+.3f}).", ""]
(ROOT / "docs" / "STRATEGIES.md").write_text("\n".join(out))
