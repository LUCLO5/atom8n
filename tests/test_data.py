"""Ingestion on small hand-made archives. No licensed data is used in tests."""

import datetime as dt
import hashlib
import json
import zipfile

import numpy as np
import pytest
import zstandard

from atom8n.calendar import RTH_OPEN, is_standard_day, slot
from atom8n.data import Sessions
from atom8n.features import Features
from atom8n.holdout import HoldoutSealed, Permit
from atom8n.ingest import DataError, ingest
from atom8n.instruments import expiry_year, round_tick

FAKE = Permit("synthetic-test-data", "none")  # hand-made bars with 2024 dates, not market data
HEAD = "ts_event,rtype,publisher_id,instrument_id,open,high,low,close,volume,symbol\n"


def archive(path, rows, schema="ohlcv-1m", tamper=False):
    raw = zstandard.ZstdCompressor().compress((HEAD + "".join(rows)).encode())
    name = "x.ohlcv-1m.csv.zst"
    digest = hashlib.sha256(raw + (b"x" if tamper else b"")).hexdigest()
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, raw)
        z.writestr("metadata.json", json.dumps({"query": {"schema": schema, "dataset": "GLBX.MDP3", "symbols": ["NQ.FUT"]}}))
        z.writestr("manifest.json", json.dumps({"files": [{"filename": name, "hash": "sha256:" + digest}]}))
        z.writestr("condition.json", "[]")
    return path


def row(ts, iid, px, vol, sym):
    return f"{ts:%Y-%m-%dT%H:%M}:00.000000000Z,33,1,{iid},{px},{px + 1},{px - 1},{px},{vol},{sym}\n"


def make_days(dates, lead):
    out = []
    for i, d in enumerate(dates):
        off = 5 if 3 <= d.month <= 10 else 6  # crude DST, good enough for the chosen dates
        for m in range(390):
            t = dt.datetime(d.year, d.month, d.day, 8, 30) + dt.timedelta(hours=off, minutes=m)
            out.append(row(t, 1, 100 + i, 10 if lead[i] == 1 else 1, "NQH4"))
            out.append(row(t, 2, 200 + i, 10 if lead[i] == 2 else 1, "NQM4"))
    return out


def test_roll_is_causal_and_prior_stats_use_the_same_contract(tmp_path):
    days = [dt.date(2024, 3, 4) + dt.timedelta(i) for i in range(5)]
    a = archive(tmp_path / "a.zip", make_days(days, [1, 1, 2, 2, 2]) + [row(dt.datetime(2024, 3, 4, 15), 9, 5, 5, "NQH4-NQM4")])
    rep = ingest(a, tmp_path / "s.npz", tmp_path / "r.json", FAKE)
    s = Sessions.load(tmp_path / "s.npz", FAKE)
    assert list(s.symbols) == ["NQH4", "NQH4", "NQM4", "NQM4"]  # volume moved on day 3, so we roll on day 4
    assert s.prev[2, 3] == 202  # prior close of the NEW contract, not the old one's 102
    assert rep["spread_rows_excluded"] == 1 and len(rep["rolls"]) == 1
    f = Features(s).roll_factor
    assert f[1] == 1 and f[2] == pytest.approx(202 / 102)


def test_duplicates_disorder_and_bad_rows_are_counted(tmp_path):
    days = [dt.date(2024, 1, 8) + dt.timedelta(i) for i in range(3)]
    rows = make_days(days, [1, 1, 1])
    rows += [rows[0], "2024-01-08T14:31:00.000000000Z,33,1,1,100.10,101,99,100,5,NQH4\n"]
    rep = ingest(archive(tmp_path / "a.zip", rows), tmp_path / "s.npz", tmp_path / "r.json", FAKE)
    assert rep["out_of_order_rows"] >= 1 and rep["duplicate_rows"] == 2


def test_tampered_and_wrong_schema_archives_are_rejected(tmp_path):
    with pytest.raises(DataError, match="checksum"):
        ingest(archive(tmp_path / "a.zip", [], tamper=True), tmp_path / "s", tmp_path / "r")
    with pytest.raises(DataError, match="OHLCV"):
        ingest(archive(tmp_path / "b.zip", [], schema="trades"), tmp_path / "s", tmp_path / "r")


def test_daylight_saving_keeps_the_cash_open_in_place(tmp_path):
    # US clocks changed on Sunday 10 March 2024: 8:30 CT is 14:30 UTC on Friday and 13:30 UTC on Monday
    rows = []
    for d, h in ((7, 14), (8, 14), (11, 13)):
        for m in range(390):
            rows.append(row(dt.datetime(2024, 3, d, h, 30) + dt.timedelta(minutes=m), 1, 100, 5, "NQH4"))
    ingest(archive(tmp_path / "a.zip", rows), tmp_path / "s.npz", tmp_path / "r.json", FAKE)
    s = Sessions.load(tmp_path / "s.npz", FAKE)
    assert [int(np.argmax(~np.isnan(r))) for r in s.c] == [RTH_OPEN, RTH_OPEN]
    assert slot(17, 0) == 0 and slot(16, 59) == 1439


def test_calendar_and_symbols():
    closed = ["2024-03-29", "2024-07-03", "2024-11-28", "2024-11-29", "2024-12-24", "2026-06-19", "2025-01-20"]
    assert not any(is_standard_day(dt.date.fromisoformat(d)) for d in closed)
    assert is_standard_day(dt.date(2021, 6, 18)) and is_standard_day(dt.date(2024, 7, 5))
    assert expiry_year("NQH3", 2013) == 2013 and expiry_year("NQH3", 2021) == 2023 and expiry_year("NQZ9", 2025) == 2029
    assert round_tick(100.13) == 100.25 and round_tick(100.13, how="down") == 100.0




def test_ingest_drops_the_sealed_years_and_loader_refuses_them(tmp_path):
    days = [dt.date(2022, 12, 27) + dt.timedelta(i) for i in range(4)] + [dt.date(2023, 1, 3), dt.date(2023, 1, 4)]
    a = archive(tmp_path / "a.zip", make_days(days, [1] * 6))
    rep = ingest(a, tmp_path / "s.npz", tmp_path / "r.json")
    s = Sessions.load(tmp_path / "s.npz")
    assert str(s.dates[-1]) == "2022-12-30" and rep["last_date"] == "2022-12-30" and "2023" not in (tmp_path / "r.json").read_text().replace(
        rep["sealed_from"], "")
    ingest(a, tmp_path / "full.npz", tmp_path / "r2.json", FAKE)
    with pytest.raises(HoldoutSealed):
        Sessions.load(tmp_path / "full.npz")
