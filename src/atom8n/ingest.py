"""Databento GLBX ohlcv-1m ingestion: verify, clean, map contracts, roll, and grid by session.

Output is a compressed .npz with one row per trade date:
  cur_*   bars of the contract traded that day (real, executable prices, never back-adjusted)
  prev_*  statistics of the previous session measured ON THE SAME CONTRACT, so prior highs/lows
          are correct across rolls without any price adjustment.
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
import zstandard

from . import holdout
from .calendar import MINUTES, RTH_CLOSE, RTH_OPEN, is_standard_day
from .config import file_sha256
from .instruments import expiry_year

EXPECTED = ["ts_event", "rtype", "publisher_id", "instrument_id", "open", "high", "low", "close", "volume", "symbol"]


class DataError(RuntimeError):
    pass


def read_archive(path: Path) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Read a Databento batch zip. Checks the manifest hash and schema rather than trusting the name."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        meta = json.loads(z.read("metadata.json"))
        manifest = json.loads(z.read("manifest.json"))
        condition = json.loads(z.read("condition.json")) if "condition.json" in names else []
        schema = meta["query"]["schema"]
        if not schema.startswith("ohlcv"):
            raise DataError(f"this loader handles OHLCV bars only, archive holds '{schema}' (trades/quotes/book)")
        data = [n for n in names if n.endswith(".csv.zst")]
        if not data:
            raise DataError("no .csv.zst data file in archive")
        import hashlib

        hashes = {f["filename"]: f["hash"].split(":")[1] for f in manifest["files"]}
        frames = []
        for n in data:
            raw = z.read(n)
            ok = hashlib.sha256(raw).hexdigest() == hashes.get(n)
            if not ok:
                raise DataError(f"checksum mismatch for {n}")
            buf = io.BytesIO()
            zstandard.ZstdDecompressor().copy_stream(io.BytesIO(raw), buf)
            buf.seek(0)
            frames.append(pl.read_csv(buf, schema_overrides=dict.fromkeys(["open", "high", "low", "close"], pl.Float64)))
    df = pl.concat(frames)
    if df.columns != EXPECTED:
        raise DataError(f"unexpected columns {df.columns}")
    info = {
        "dataset": meta["query"]["dataset"], "schema": schema, "symbols": meta["query"]["symbols"],
        "archive_sha256": file_sha256(path),
        "degraded_dates": [c["date"] for c in condition if c["condition"] != "available"],
    }
    return df, info


def clean(df: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, Any]]:
    """Drop spreads, duplicates and invalid rows, and add Chicago trade date and minute slot."""
    rep: dict[str, Any] = {"rows_raw": df.height}
    df = df.with_columns(
        pl.col("ts_event").str.slice(0, 19).str.to_datetime("%Y-%m-%dT%H:%M:%S", time_zone="UTC").alias("ts")
    )
    rep["spread_rows_excluded"] = int(df["symbol"].str.contains("-").sum())
    df = df.filter(~pl.col("symbol").str.contains("-"))
    rep["out_of_order_rows"] = int((df["ts"].diff().dt.total_seconds() < 0).sum())
    before = df.height
    df = df.unique(subset=["ts", "instrument_id"], keep="first").sort("ts", "instrument_id")
    rep["duplicate_rows"] = before - df.height
    ok = (
        (pl.col("low") > 0)
        & (pl.col("high") >= pl.max_horizontal("open", "close", "low"))
        & (pl.col("low") <= pl.min_horizontal("open", "close"))
        & (pl.col("volume") > 0)
    )
    for c in ("open", "high", "low", "close"):
        ok = ok & (((pl.col(c) * 4).round(0) - pl.col(c) * 4).abs() < 1e-6)
    before = df.height
    df = df.filter(ok)
    rep["invalid_rows"] = before - df.height
    ct = pl.col("ts").dt.convert_time_zone("America/Chicago")
    mins = ct.dt.hour().cast(pl.Int32) * 60 + ct.dt.minute().cast(pl.Int32)
    df = df.with_columns(
        ((mins - 1020) % 1440).alias("slot"),
        pl.when(mins >= 1020).then(ct.dt.date() + pl.duration(days=1)).otherwise(ct.dt.date()).alias("date"),
    )
    rep["rows_in_maintenance_hour"] = int((df["slot"] >= MINUTES).sum())
    df = df.filter(pl.col("slot") < MINUTES)
    rep["rows_clean"] = df.height
    return df, rep


def choose_front(df: pl.DataFrame) -> list[tuple[Any, int]]:
    """Causal roll: trade the contract with the most volume on the PREVIOUS date; never roll backwards."""
    first = df.group_by("instrument_id").agg(
        pl.col("symbol").first(), pl.col("ts").min().dt.year().alias("y")
    )
    expiry = {}
    for iid, sym, y in first.select("instrument_id", "symbol", "y").iter_rows():
        month = {"H": 3, "M": 6, "U": 9, "Z": 12}[sym[-2]]
        expiry[iid] = expiry_year(sym, y) * 100 + month
    vol = df.group_by("date", "instrument_id").agg(pl.col("volume").sum()).sort("date")
    by_date: dict[Any, dict[int, int]] = {}
    for d, iid, v in vol.iter_rows():
        by_date.setdefault(d, {})[iid] = v
    dates = [d for d in sorted(by_date) if d.weekday() < 5]
    out, held, prev = [], None, None
    for d in dates:
        if prev is not None:
            lead = max(by_date[prev], key=lambda k: by_date[prev][k])
            if held is None or expiry[lead] > expiry[held]:
                held = lead
            if held not in by_date[d]:  # expired without a volume lead change
                later = [k for k in by_date[d] if expiry[k] > expiry[held]]
                if not later:
                    prev = d
                    continue
                held = min(later, key=lambda k: expiry[k])
            out.append((d, held))
        prev = d
    return out


def build_sessions(df: pl.DataFrame, info: dict[str, Any], rep: dict[str, Any], out: Path) -> dict[str, Any]:
    front = choose_front(df)
    n = len(front)
    grid = {f: np.full((n, MINUTES), np.nan, np.float64) for f in "ohlc"}
    vol = np.zeros((n, MINUTES), np.int64)
    keep = {iid for _, iid in front}
    parts = {
        (k[0], k[1]): g
        for k, g in df.filter(pl.col("instrument_id").is_in(list(keep))).partition_by(
            ["date", "instrument_id"], as_dict=True
        ).items()
    }
    names = dict(df.select("instrument_id", "symbol").unique(subset=["instrument_id"]).iter_rows())
    prev_stats = np.full((n, 5), np.nan)  # prior cash session O,H,L,C and full-session C, same contract
    symbols, all_dates = [], [d for d, _ in front]
    for r, (d, iid) in enumerate(front):
        g = parts[(d, iid)]
        s = g["slot"].to_numpy()
        for f, col in zip("ohlc", ("open", "high", "low", "close")):
            grid[f][r, s] = g[col].to_numpy()
        vol[r, s] = g["volume"].to_numpy()
        symbols.append(names[iid])
        if r:
            p = parts.get((all_dates[r - 1], iid))
            if p is not None:
                q = p.filter((pl.col("slot") >= RTH_OPEN) & (pl.col("slot") < RTH_CLOSE))
                if q.height:
                    prev_stats[r] = [q["open"][0], q["high"].max(), q["low"].min(), q["close"][-1], p["close"][-1]]
    rth_missing = np.isnan(grid["c"][:, RTH_OPEN:RTH_CLOSE]).sum(1)
    std = np.array([is_standard_day(d) for d in all_dates])
    degraded = np.array([str(d) in set(info["degraded_dates"]) for d in all_dates])
    tradable = std & ~degraded & (rth_missing <= 15) & ~np.isnan(prev_stats[:, 0])
    iids = np.array([i for _, i in front])
    rolls = np.flatnonzero(np.r_[False, iids[1:] != iids[:-1]])
    rep |= {
        **info,
        "first_date": str(all_dates[0]), "last_date": str(all_dates[-1]), "sessions": n,
        "tradable_sessions": int(tradable.sum()),
        "excluded": {
            "holiday_or_early_close": int((~std).sum()),
            "vendor_degraded": int((degraded & std).sum()),
            "over_15_missing_cash_minutes": int((std & ~degraded & (rth_missing > 15)).sum()),
        },
        "missing_cash_minutes_on_tradable_days": int(rth_missing[tradable].sum()),
        "rolls": [{"date": str(all_dates[i]), "from": symbols[i - 1], "to": symbols[i]} for i in rolls],
        "instruments_present": ["NQ"], "mnq_present": False,
        "data_type": "OHLCV bars only: no trades, quotes or order book",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out, dates=np.array(all_dates, dtype="datetime64[D]"), symbols=np.array(symbols), iid=iids,
        o=grid["o"], h=grid["h"], l=grid["l"], c=grid["c"], v=vol, prev=prev_stats, tradable=tradable,
    )
    rep["sessions_sha256"] = file_sha256(out)
    return rep


def ingest(archive: Path, out: Path, report: Path, permit: holdout.Permit | None = None) -> dict[str, Any]:
    raw, info = read_archive(archive)
    if permit is None:  # drop the sealed years first, so nothing downstream can see or summarise them
        cut = str(holdout.SEAL_START)
        raw = raw.filter(pl.col("ts_event").str.slice(0, 10) < cut)
        info["degraded_dates"] = [d for d in info["degraded_dates"] if d < cut]
        info["sealed_from"] = cut
    df, rep = clean(raw)
    if permit is None:
        df = df.filter(pl.col("date") < holdout.SEAL_START.astype(object))
    rep = build_sessions(df, info, rep, out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(rep, indent=1, default=str))
    return rep
