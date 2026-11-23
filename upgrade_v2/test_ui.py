"""Kiểm tra giao diện bằng dữ liệu dựng và cơ sở dữ liệu tạm."""
import json
from datetime import time
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from streamlit.testing.v1 import AppTest

from settings import ROOT
from storage import initialize
from test_finance import quote


class InterfaceChecks(unittest.TestCase):
    def project(self, partial=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "test.db"
        initialize(path)
        with closing(sqlite3.connect(path)) as db:
            with db:
                for symbol in ("ACB", "MBB", "TCB", "VPB", "STB"):
                    record = quote(symbol)
                    if partial:
                        record["askVol3"] = None
                    db.execute("INSERT INTO rest_snapshots(received_at,symbol,market_json) VALUES (?,?,?)",
                               ("2026-11-02T09:00:00+07:00", symbol, json.dumps(record)))
        bootstrap = f"import sys\nfrom pathlib import Path\nsys.path.insert(0, {str(ROOT)!r})\nfrom app import main\nmain(Path({str(path)!r}), Path({str(path.parent / 'demo.db')!r}))"
        return AppTest.from_string(bootstrap, default_timeout=15).run()

    def test_overview_and_quantity_changes(self):
        app = self.project()
        self.assertEqual(len(app.exception), 0)
        app.sidebar.number_input[0].set_value(1000).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("bao phủ đủ 1,000" in element.value for element in app.success))
        app.sidebar.radio[0].set_value("Bán").run()
        self.assertEqual(len(app.exception), 0)

    def test_empty_stream_and_missing_demo(self):
        app = self.project()
        app.sidebar.selectbox[1].select("WebSocket").run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("chưa có bản ghi" in item.value for item in app.warning))
        app.sidebar.selectbox[0].select("Dữ liệu mô phỏng để học cách dùng").run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("Chưa có cơ sở dữ liệu" in item.value for item in app.warning))

    def test_multiday_window_and_empty_observations(self):
        app = self.project()
        app.checkbox[0].check().run()
        self.assertEqual(len(app.exception), 0)
        tables = [x.value for x in app.dataframe if "Ngày UTC+7" in x.value.columns]
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]["Bản ghi trong khung"].sum(), 0)
        app.time_input[0].set_value(time(9)).run()
        app.time_input[1].set_value(time(9, 1)).run()
        self.assertEqual(len(app.exception), 0)
        tables = [x.value for x in app.dataframe if "Ngày UTC+7" in x.value.columns]
        self.assertEqual(tables[0]["Bản ghi trong khung"].sum(), 5)
        self.assertEqual(len(app.get("download_button")), 1)

    def test_incomplete_book_does_not_crash(self):
        app = self.project(partial=True)
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("Thiếu hoặc sai" in element.value for element in app.warning))


if __name__ == "__main__":
    unittest.main(verbosity=2)
