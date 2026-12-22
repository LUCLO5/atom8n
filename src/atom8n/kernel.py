"""Fast research path: turn signals into one-contract trades, before costs.

Costs never change which orders trigger, so they are applied afterwards and every cost scenario
can be read off one pass. tests/test_engine.py proves this agrees with the event-driven engine.
"""

from __future__ import annotations

import numpy as np

from .data import Sessions
from .fills import TICK, Kind
from .strategies.base import Signals

TRADE = np.dtype([
    ("row", "i4"), ("side", "i1"), ("in_slot", "i4"), ("out_slot", "i4"), ("entry", "f8"), ("exit", "f8"),
    ("risk", "f8"), ("gross", "f8"), ("mae", "f8"), ("mfe", "f8"), ("slip_sides", "i1"), ("reason", "U8"),
])


def _first(mask: np.ndarray) -> int:
    i = int(mask.argmax()) if mask.size else 0
    return i if mask.size and mask[i] else -1


def simulate(s: Sessions, sig: Signals, max_trades: int = 1, latency: int = 0,
             flip: np.ndarray | None = None) -> np.ndarray:
    """One position at a time. `latency` delays every market action by whole bars.

    `flip` (+1/-1 per intent) mirrors trades for the random-direction benchmark.
    """
    x = sig.intents
    out: list[tuple] = []  # type: ignore[type-arg]
    if not len(x):
        return np.zeros(0, TRADE)
    starts = np.flatnonzero(np.r_[True, x["row"][1:] != x["row"][:-1]])
    ends = np.r_[starts[1:], len(x)]
    for a, b in zip(starts, ends):
        r = int(x["row"][a])
        O, H, L, C = s.o[r], s.h[r], s.l[r], s.c[r]
        busy, n, i = -1, 0, a
        while i < b and n < max_trades:
            q = x[i]
            group = [i]
            if q["oco"] >= 0:
                while group[-1] + 1 < b and x["oco"][group[-1] + 1] == q["oco"] and x["slot"][group[-1] + 1] == q["slot"]:
                    group.append(group[-1] + 1)
            i = group[-1] + 1
            if q["slot"] < busy:
                continue
            t = _trade(x, group, O, H, L, C, latency, sig, r, flip)
            if t is None:
                continue
            out.append((r, *t))
            busy, n = t[2], n + 1
    return np.array(out, TRADE) if out else np.zeros(0, TRADE)


def _entry(q: np.void, O: np.ndarray, H: np.ndarray, L: np.ndarray, lat: int) -> tuple[int, float] | None:
    a, z = int(q["slot"]) + 1 + lat, int(q["expiry"])
    side, k, px = int(q["side"]), int(q["kind"]), float(q["price"])
    if k == Kind.MARKET:
        for t in range(a, min(a + 5, int(q["exit_slot"]))):
            if O[t] == O[t]:
                return t, float(O[t])
        return None
    if k == Kind.STOP:
        j = _first(H[a : z + 1] >= px if side > 0 else L[a : z + 1] <= px)
        if j < 0:
            return None
        o = float(O[a + j])
        return a + j, max(o, px) if side > 0 else min(o, px)
    j = _first(L[a : z + 1] <= px - TICK if side > 0 else H[a : z + 1] >= px + TICK)
    return None if j < 0 else (a + j, px)


def _trade(x, group, O, H, L, C, lat, sig, r, flip):  # type: ignore[no-untyped-def]
    best = None
    for g in group:
        e = _entry(x[g], O, H, L, lat)
        if e is None:
            continue
        # Same-bar double trigger: take the side nearer the open. Its stop sits inside the bar, so it loses.
        key = (e[0], abs(e[1] - O[e[0]]))
        if best is None or key < best[0]:
            best = (key, g, e)
    if best is None:
        return None
    _, g, (t0, fill) = best
    q = x[g]
    side, stop, tgt = int(q["side"]), float(q["stop"]), float(q["target"])
    risk = side * (float(q["price"]) - stop)
    if side * (fill - stop) <= 0:
        return None  # gapped through its own stop before entry: order cancelled
    if flip is not None and flip[g] < 0:
        stop, tgt, side = 2 * fill - stop, 2 * fill - tgt, -side
    market = q["kind"] == Kind.MARKET
    x1 = int(q["exit_slot"])
    if t0 >= x1:
        return None
    h, l, o = H[t0:x1], L[t0:x1], O[t0:x1]
    adv, fav = (l, h) if side > 0 else (h, l)
    level = np.full(len(h), stop)
    if q["trail"] == q["trail"]:
        peak = np.fmax.accumulate(side * fav) if len(fav) else fav
        tr = side * (np.r_[side * stop, peak[:-1] - q["trail"]])
        level = np.fmax(stop, tr) if side > 0 else np.fmin(stop, tr)
        level = np.floor(level / TICK + 1e-9) * TICK if side > 0 else np.ceil(level / TICK - 1e-9) * TICK
    js = _first(side * (adv - level) <= 0)
    jt = -1
    if tgt == tgt:
        hit = side * (fav - tgt) >= TICK
        if not market and len(hit):
            hit = hit.copy()
            hit[0] = False  # order of events inside the entry bar is unknown: no credit
        jt = _first(hit)
    jx = -1
    flags = sig.exit_long if side > 0 else sig.exit_short
    if flags is not None and flip is None:
        j = _first(flags[r, t0:x1])
        if j >= 0:
            jx = j + 1 + lat
    n = len(h)
    cand = [(js, 0), (jt, 1), (jx if jx < n else -1, 2)]
    # a flagged exit fills at the bar's open, so it precedes that bar's stop or target
    live = [(j if k < 2 else j - 0.5, k, j) for j, k in cand if j >= 0]
    if live:
        _, kind, j = min(live)
    else:
        kind, j = 3, n
    if kind == 2:
        while j < n and o[j] != o[j]:
            j += 1
        if j >= n:
            kind = 3
    if kind == 0:
        px = float(level[j]) if (j == 0) else (min(o[j], level[j]) if side > 0 else max(o[j], level[j]))
        upto, slips, why = j, 1, "stop"
    elif kind == 1:
        px, upto, slips, why = tgt, j + 1, 0, "target"
    elif kind == 2:
        px, upto, slips, why = float(o[j]), j, 1, "signal"
    else:
        # If the market is halted at the exit time, the exit waits for the next print.
        wait = _first(~np.isnan(O[x1:]))
        if wait >= 0:
            px = float(O[x1 + wait])
            j, upto, slips, why = n + wait, n, 1, "time"
        else:
            seen = C[t0:x1][~np.isnan(C[t0:x1])]
            px = float(seen[-1])
            j, upto, slips, why = n, n, 1, "time"
    a, f = adv[:upto], fav[:upto]
    mae = max(0.0, float(np.nanmax(side * (fill - a)))) if np.isfinite(a).any() else 0.0
    mfe = max(0.0, float(np.nanmax(side * (f - fill)))) if np.isfinite(f).any() else 0.0
    gross = side * (px - fill)
    mae = max(mae, -gross)
    slips += int(q["kind"] in (Kind.MARKET, Kind.STOP, Kind.STOP_LIMIT))
    return side, t0, t0 + j, fill, px, risk, gross, mae, mfe, slips, why
