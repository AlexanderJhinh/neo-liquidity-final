import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from storage import initialize, read_health, read_history, write_health
from test_finance import quote


class StorageChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        initialize(self.path)

    def insert(self, timestamp, record):
        with closing(sqlite3.connect(self.path)) as db:
            with db:
                db.execute("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)",
                           (timestamp, "ACB", json.dumps(record)))

    def test_legacy_rest_compatibility_and_utc(self):
        self.insert("2026-11-02T18:00:00+00:00", quote())
        initialize(self.path)
        rows, invalid = read_history(self.path, "REST", "ACB")
        self.assertEqual(invalid, 0)
        self.assertEqual(rows[0]["received"].isoformat(), "2026-11-03T01:00:00+07:00")
        self.assertEqual(rows[0]["stock"], quote())

    def test_missing_timezone_and_wrong_symbol(self):
        self.insert("2026-11-02T09:00:00", quote())
        self.insert("2026-11-02T09:00:00+07:00", quote("MBB"))
        rows, invalid = read_history(self.path, "REST", "ACB")
        self.assertEqual(rows, [])
        self.assertEqual(invalid, 2)

    def test_demo_not_mixed_with_real(self):
        self.insert("2026-11-02T09:00:00+07:00", {**quote(), "synthetic": True})
        self.assertEqual(read_history(self.path, "REST", "ACB"), ([], 1))
        self.assertEqual(len(read_history(self.path, "REST", "ACB", allow_demo=True)[0]), 1)

    def test_empty_stream_is_explicit(self):
        self.assertEqual(read_history(self.path, "WebSocket", "ACB"), ([], 0))

    def test_run_health_updates_single_run(self):
        with closing(sqlite3.connect(self.path)) as db:
            write_health(db, "run1", {"status": "collecting", "saved": 0})
            write_health(db, "run1", {"status": "completed", "saved": 3})
        health = read_health(self.path)
        self.assertEqual(health["status"], "completed")
        self.assertEqual(health["saved"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
