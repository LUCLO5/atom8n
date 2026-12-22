"""Exploratory look at 2013-2018 ONLY, to generate hypotheses for protocol v2.

Every statistic printed is counted. The count is carried into the multiple-testing correction.
"""

import numpy as np

from atom8n.calendar import RTH_CLOSE, RTH_OPEN, slot, slot_to_str
from atom8n.features import ffill_rows
from atom8n.orchestrator import Research

R = Research(log=lambda *a: None)
s, f, rows = R.s, R.f, R.train_rows
assert str(s.dates[rows[-1]]) < "2019"
C = np.log(ffill_rows(s.c)[rows])
O = np.log(f.rth_open[rows])
PC = np.log(f.prev_close[rows])
atr = f.atr_pct[rows]
ok = np.isfinite(atr) & np.isfinite(PC)
C, O, PC, atr = C[ok], O[ok], PC[ok], atr[ok]
looks = 0


def tstat(x):
    x = x[np.isfinite(x)]
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def at(h, m=0):
    return C[:, slot(h, m) - 1]


def show(name, x, n=True):
    global looks
    looks += 1
    print(f"  {name:<46} mean/ATR {np.nanmean(x):+.4f}  t {tstat(x):+.2f}  n {np.isfinite(x).sum()}")


close = C[:, RTH_CLOSE - 1]
print("A. half-hour drift, in ATR")
for a in range(slot(18), slot(15, 30), 30):
    show(f"{slot_to_str(a)}", (C[:, a + 29] - C[:, a - 1]) / atr)
print("B. sign of the move so far, applied to the rest of the day")
for h, m in ((9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (12, 0), (13, 0), (14, 0)):
    z = (at(h, m) - O) / atr
    y = (close - at(h, m)) / atr
    show(f"from open to {h}:{m:02d}, all", np.sign(z) * y)
    show("   only moves over 0.4 ATR", np.where(abs(z) > 0.4, np.sign(z) * y, np.nan))
    show("   only moves under 0.15 ATR (faded)", np.where(abs(z) < 0.15, -np.sign(z) * y, np.nan))
print("C. overnight and prior day into today")
on = (O - PC) / atr
day = (close - O) / atr
prev = np.r_[np.nan, day[:-1]]
show("overnight sign -> first 30 min", np.sign(on) * (at(9, 0) - O) / atr)
show("overnight sign -> open to close", np.sign(on) * day)
show("prior day sign -> open to close", np.sign(prev) * day)
show("prior day sign -> overnight", np.sign(prev) * on)
show("after prior day under -0.6 ATR: open to close", np.where(prev < -0.6, day, np.nan))
show("after prior day over +0.6 ATR: open to close", np.where(prev > 0.6, day, np.nan))
show("after prior day under -0.6 ATR: overnight", np.where(prev < -0.6, on, np.nan))
print("D. lag-one persistence by bar size and part of day (sign of last bar times next)")
for k in (5, 15, 30, 60):
    for a, b, nm in ((slot(8, 30), slot(10, 30), "morning"), (slot(10, 30), slot(13), "midday"), (slot(13), slot(15), "afternoon")):
        g = C[:, a - 1 : b : k]
        r = np.diff(g, axis=1)
        show(f"{k}-minute bars, {nm}", (np.sign(r[:, :-1]) * r[:, 1:]).mean(1) / atr)
print("E. volume and range conditioning of first half hour")
v = s.v[rows][ok][:, RTH_OPEN : RTH_OPEN + 30].sum(1).astype(float)
rv = np.full(len(v), np.nan)
for i in range(20, len(v)):
    rv[i] = v[i] / v[i - 20 : i].mean()
z = (at(9, 0) - O) / atr
y = (close - at(9, 0)) / atr
for nm, m in (("high relative volume", rv > 1.25), ("low relative volume", rv < 0.8)):
    show(f"follow first 30 min, {nm}", np.where(m, np.sign(z) * y, np.nan))
ratio = np.full(len(atr), np.nan)
for i in range(60, len(atr)):
    ratio[i] = atr[i] / np.median(atr[i - 60 : i])
for nm, m in (("volatility rising", ratio > 1.15), ("volatility falling", ratio < 0.87)):
    show(f"follow first 30 min, {nm}", np.where(m, np.sign(z) * y, np.nan))
print("F. weekday, open to close")
wd = (s.dates[rows][ok].astype("datetime64[D]").astype(int) + 3) % 7
for d, nm in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
    show(nm, np.where(wd == d, day, np.nan))
print("G. where the morning closes in its range -> afternoon")
hi, lo = np.log(f.cummax[rows][ok][:, 209]), np.log(f.cummin[rows][ok][:, 209])
loc = (at(12, 0) - lo) / (hi - lo)
y = (close - at(12, 0)) / atr
show("top fifth at noon, long", np.where(loc > 0.8, y, np.nan))
show("bottom fifth at noon, short", np.where(loc < 0.2, -y, np.nan))
show("middle, long", np.where((loc > 0.4) & (loc < 0.6), y, np.nan))
print(f"\nLOOKS: {looks}")
