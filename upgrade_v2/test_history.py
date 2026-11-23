"""Hồi quy ngày cũ >10.000 bản, đổi múi giờ, khung so sánh và dữ liệu thiếu."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, time
from pathlib import Path

from analytics import daily_summary
from storage import VN_TIME, history_dates, initialize, read_history
from test_finance import quote


class HistoryChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        initialize(self.path)

    def test_old_day_survives_over_ten_thousand_newer_records(self):
        payload = json.dumps(quote())
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)",
                       ("2026-11-17T11:10:00+07:00", "ACB", payload))
            db.executemany("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)",
                           [("2026-11-18T11:10:00+07:00", "ACB", payload)] * 10005)
        self.assertEqual(history_dates(self.path, "REST", ("ACB",)), ["2026-11-18", "2026-11-17"])
        old, _ = read_history(self.path, "REST", "ACB", limit=None, day="2026-11-17")
        new, _ = read_history(self.path, "REST", "ACB", limit=None, day="2026-11-18")
        self.assertEqual(len(old), 1)
        self.assertEqual(len(new), 10005)

    def test_day_filter_uses_vietnam_day_for_utc_timestamps(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)",
                       ("2026-11-17T18:00:00+00:00", "ACB", json.dumps(quote())))
        self.assertEqual(history_dates(self.path, "REST", ("ACB",)), ["2026-11-18"])
        rows, _ = read_history(self.path, "REST", "ACB", limit=None, day="2026-11-18")
        self.assertEqual(rows[0]["received"].hour, 1)
        self.assertEqual(read_history(self.path, "REST", "ACB", day="2026-11-17")[0], [])

    def test_invalid_json_and_demo_stay_excluded_in_selected_day(self):
        demo = {**quote(), "synthetic": True}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)",
                           [("2026-11-17T11:10:00+07:00", "ACB", payload)
                            for payload in (json.dumps(quote()), "bad JSON", json.dumps(demo))])
        rows, invalid = read_history(self.path, "REST", "ACB", limit=None, day="2026-11-17")
        self.assertEqual((len(rows), invalid), (1, 2))

    def test_empty_stream_dates_are_empty(self):
        self.assertEqual(history_dates(self.path, "WebSocket", ("ACB",)), [])

    def test_common_window_is_end_exclusive_and_counts_repeats(self):
        def row(i, stamp, stock=None):
            return {"id": i, "received": datetime.fromisoformat("2026-11-17T" + stamp + "+07:00"),
                    "stock": stock or quote()}
        rows = [row(1, "11:04:59"), row(2, "11:05:00"), row(3, "11:05:30"), row(4, "11:25:00")]
        frame = daily_summary("2026-11-17", {"ACB": rows, "STB": []}, time(11, 5), time(11, 25)).set_index("Mã")
        self.assertEqual(frame.loc["ACB", "Bản ghi trong khung"], 2)
        self.assertEqual(frame.loc["ACB", "Lặp nội dung trong khung"], 1)
        self.assertEqual(frame.loc["ACB", "Phút có quan sát"], 1)
        self.assertEqual(frame.loc["STB", "Bản ghi trong khung"], 0)
        self.assertTrue(frame.loc["STB", "Spread trung vị (%)"] != frame.loc["STB", "Spread trung vị (%)"])
        with self.assertRaises(ValueError):
            daily_summary("2026-11-17", {}, time(12), time(11))


if __name__ == "__main__":
    unittest.main(verbosity=2)
