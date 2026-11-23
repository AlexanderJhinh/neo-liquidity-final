"""Kiểm chứng ảnh chụp NEO và xuất các bảng báo cáo, không gọi API.

Mặc định giải nén bản đã chốt vào thư mục tạm. --db cho phép kiểm tra DB
khác ở chế độ chỉ đọc. Các CSV chỉ mô tả những phút thực sự quan sát được.
"""
import argparse
import gzip
import hashlib
import io
import json
import math
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import closing
from datetime import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "upgrade_v2"))
import avro.io
import avro.schema
import pandas as pd
from analytics import daily_summary
from finance import indicators, simulate
from settings import SYMBOLS
from storage import history_dates, read_history


def close_number(actual, expected):
    if expected is None:
        assert actual is None
    else:
        assert actual is not None and math.isclose(float(actual), float(expected),
                                                  rel_tol=1e-10, abs_tol=1e-8)


def independent_finance(stock):
    """Tính riêng bằng Decimal từ trường gốc; không gọi book_levels."""
    D = lambda x: Decimal(str(x))
    b = [D(stock[f"bidPrice{i}"]) for i in (1, 2, 3)]
    a = [D(stock[f"askPrice{i}"]) for i in (1, 2, 3)]
    bv = [D(stock[f"bidVol{i}"]) for i in (1, 2, 3)]
    av = [D(stock[f"askVol{i}"]) for i in (1, 2, 3)]
    assert all(q >= 0 and q == int(q) for q in bv + av)
    assert b[0] >= b[1] >= b[2] > 0 and 0 < a[0] <= a[1] <= a[2]
    assert b[0] <= a[0]
    buy, sell = sum(bv), sum(av)
    expected = {"bid": buy, "ask": sell,
                "bid_value": sum(p*q for p, q in zip(b, bv)),
                "ask_value": sum(p*q for p, q in zip(a, av)),
                "spread": (a[0]-b[0])/((a[0]+b[0])/2)*100,
                "imbalance": (buy-sell)/(buy+sell) if buy+sell else None}
    result = indicators(stock)
    for key, value in expected.items():
        close_number(result[key], value)
    for direction, prices, volumes, sign in (("Mua", a, av, 1), ("Bán", b, bv, -1)):
        remaining = 100000
        amount = Decimal(0)
        best = next((p for p, q in zip(prices, volumes) if q > 0), None)
        for p, q in zip(prices, volumes):
            n = min(remaining, int(q))
            amount += p*n
            remaining -= n
        filled = 100000-remaining
        average = amount/filled if filled else None
        sim = simulate(stock, direction, 100000)
        assert sim["filled"] == filled and sim["unfilled"] == remaining
        assert sim["status"] == ("full" if remaining == 0 else "partial")
        close_number(sim["notional"], amount)
        close_number(sim["average_price"], average)
        close_number(sim["impact_pct"], sign*(average-best)/best*100 if filled else None)


def audit(path, output):
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        schemas = {}
        for key, text in db.execute("SELECT schema_hash,schema_json FROM stream_schemas"):
            schemas[key] = {int(i): avro.schema.parse(x if isinstance(x, str) else json.dumps(x))
                            for i, x in json.loads(text).items()}
        total = 0
        for symbol, key, sid, text, raw in db.execute(
                "SELECT symbol,schema_hash,schema_id,market_json,raw_packet FROM stream_snapshots"):
            assert raw and raw[0] == sid
            stream = io.BytesIO(raw[1:])
            decoded = avro.io.DatumReader(schemas[key][sid]).read(avro.io.BinaryDecoder(stream))
            stock = json.loads(text)
            assert decoded == stock and not stream.read()
            assert stock["symbol"] == symbol and symbol in SYMBOLS and not stock.get("synthetic")
            independent_finance(stock)
            total += 1
        rest = db.execute("SELECT count(*) FROM rest_snapshots").fetchone()[0]
        runs = [json.loads(x[0]) for x in db.execute("SELECT state_json FROM collector_runs")]
    frames, coverage, daily, executions = [], [], [], []
    for day in sorted(history_dates(path, "WebSocket", SYMBOLS)):
        records, invalid = {}, {}
        for s in SYMBOLS:
            records[s], invalid[s] = read_history(path, "WebSocket", s, limit=None, day=day)
            assert invalid[s] == 0, (day, s, "Malformed timestamp/JSON")
        frames.append(daily_summary(day, records, time(11, 5), time(11, 25), invalid))
        all_rows = sorted((r for rows in records.values() for r in rows),
                          key=lambda r: (r["received"], r["id"]))
        largest_gap = max(((b["received"]-a["received"]).total_seconds()
                           for a, b in zip(all_rows, all_rows[1:])), default=0)
        daily.append({"Ngày": day, "Bản tin cả ngày": len(all_rows),
                      "Nhận đầu tiên": all_rows[0]["received"].isoformat(),
                      "Nhận cuối cùng": all_rows[-1]["received"].isoformat(),
                      "Khoảng không nhận dài nhất cả ngày (s)": largest_gap})
        for symbol, rows in records.items():
            chosen = [r for r in rows if time(11, 5) <= r["received"].time() < time(11, 25)]
            last = {r["received"].strftime("%H:%M"): r for r in chosen}
            missing = sorted({f"11:{i:02}" for i in range(5, 25)}-set(last))
            coverage.append({"Ngày": day, "Mã": symbol, "Phút trong khung": 20,
                             "Phút có quan sát": len(last), "Phút không có quan sát": len(missing),
                             "Tỷ lệ phút có quan sát (%)": len(last)/20*100,
                             "Các phút không có quan sát": ", ".join(missing)})
            for direction in ("Mua", "Bán"):
                sims = [simulate(r["stock"], direction, 100000) for r in last.values()]
                statuses = Counter(x["status"] for x in sims)
                executions.append({"Ngày": day, "Mã": symbol, "Chiều": direction,
                                   "Khối lượng dự kiến": 100000, "Phút có quan sát": len(sims),
                                   "Phút đủ lượng": statuses["full"],
                                   "Phút bao phủ một phần": statuses["partial"],
                                   "Phút chưa tính được": statuses["unavailable"],
                                   "Tỷ lệ phút đủ lượng trên phút quan sát (%)":
                                       statuses["full"]/len(sims)*100 if sims else None})
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    output.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(output/"thong_ke_25_ngay_ma.csv", index=False, encoding="utf-8-sig")
    for name, rows in (("do_phu_thoi_gian.csv", coverage), ("tong_hop_ngay.csv", daily),
                       ("mo_phong_100k_theo_phut.csv", executions)):
        pd.DataFrame(rows).to_csv(output/name, index=False, encoding="utf-8-sig")
    report = {"snapshot_sha256": before, "websocket_records": total, "rest_records": rest,
              "days": len(daily), "independent_simulations_checked": total*2,
              "raw_decode_mismatches": 0, "financial_mismatches": 0,
              "common_window": "[11:05,11:25) UTC+7", "read_only_verified": True,
              "scope": "Internal consistency of observed data; not proof of complete market events",
              "collector_runs": runs}
    (output/"kiem_chung_du_lieu.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"OK: {total} ban WebSocket, {rest} ban REST, {len(daily)} ngay.")
    print(f"Doi chieu Decimal {total*2} mo phong; raw/JSON khop; DB khong thay doi.")
    print("Bang bao cao:", output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="SQLite can kiem tra, chi doc")
    parser.add_argument("--output", type=Path, default=ROOT/"docs"/"results")
    args = parser.parse_args()
    if args.db:
        audit(args.db.resolve(), args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="neo_snapshot_") as tmp:
            path = Path(tmp)/"snapshot.db"
            with gzip.open(ROOT/"data_sample"/"liquidity_sample.db.gz", "rb") as source, path.open("wb") as target:
                shutil.copyfileobj(source, target)
            audit(path, args.output.resolve())


if __name__ == "__main__":
    main()
