"""Tạo dữ liệu mô phỏng riêng để học thao tác, không dùng làm kết quả thị trường."""
import json
import random
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta

from settings import DEMO_PATH, SYMBOLS
from storage import VN_TIME, initialize


def main():
    if DEMO_PATH.exists():
        print("Da co du lieu mo phong:", DEMO_PATH)
        return
    rng = random.Random(12026)
    bases = {"ACB": 20500, "MBB": 26000, "TCB": 33000, "VPB": 28500, "STB": 35000}
    started = datetime(2026, 11, 2, 9, 0, tzinfo=VN_TIME)
    initialize(DEMO_PATH)
    rows = []
    for minute in range(45):
        for symbol in SYMBOLS:
            bid = bases[symbol] + (minute // 5 - 4) * 50 + rng.choice((-50, 0, 50))
            spread = rng.choice((50, 50, 100))
            quote = {"symbol": symbol, "synthetic": True, "tradingDate": "Dữ liệu mô phỏng"}
            for level in (1, 2, 3):
                quote[f"bidPrice{level}"] = bid - (level - 1) * 50
                quote[f"askPrice{level}"] = bid + spread + (level - 1) * 50
                quote[f"bidVol{level}"] = rng.randrange(300, 2500) * 100
                quote[f"askVol{level}"] = rng.randrange(300, 2500) * 100
            if minute == 10 and symbol == "VPB":
                quote["bidVol2"] = None
            received = (started + timedelta(minutes=minute, seconds=SYMBOLS.index(symbol))).isoformat()
            rows.append((received, symbol, json.dumps(quote, ensure_ascii=False)))
    with closing(sqlite3.connect(DEMO_PATH)) as db:
        with db:
            db.executemany("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)", rows)
    print("DA TAO 225 BAN GHI MO PHONG, KHONG PHAI DU LIEU THI TRUONG.")
    print(DEMO_PATH)


if __name__ == "__main__":
    main()

