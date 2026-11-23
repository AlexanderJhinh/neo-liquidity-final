"""Các dữ liệu trong kiểm thử là ví dụ dựng có kết quả đối chiếu trước."""
import unittest
from datetime import datetime, timedelta

from analytics import compare_latest, minute_samples, summarize
from finance import indicators, simulate
from storage import VN_TIME


def quote(symbol="ACB"):
    return {
        "symbol": symbol,
        "bidPrice1": 20450, "bidPrice2": 20400, "bidPrice3": 20350,
        "bidVol1": 2000, "bidVol2": 3000, "bidVol3": 5000,
        "askPrice1": 20500, "askPrice2": 20550, "askPrice3": 20600,
        "askVol1": 2000, "askVol2": 3000, "askVol3": 5000,
    }


class FinanceChecks(unittest.TestCase):
    def test_buy_first_level(self):
        result = simulate(quote(), "Mua", 1000)
        self.assertEqual(result["status"], "full")
        self.assertEqual(result["average_price"], 20500)
        self.assertEqual(result["impact_pct"], 0)
        self.assertEqual(result["notional"], 20500000)

    def test_buy_two_levels(self):
        result = simulate(quote(), "Mua", 2500)
        self.assertEqual([r["KL mô phỏng"] for r in result["fills"]], [2000, 500])
        self.assertEqual(result["average_price"], 20510)
        self.assertEqual(result["extra_cost"], 25000)

    def test_buy_exact_three_levels(self):
        result = simulate(quote(), "Mua", 10000)
        self.assertEqual(result["status"], "full")
        self.assertEqual(result["average_price"], 20565)
        self.assertAlmostEqual(result["impact_pct"], .3170731707)

    def test_buy_partial_does_not_extrapolate(self):
        result = simulate(quote(), "Mua", 15000)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["filled"], 10000)
        self.assertEqual(result["unfilled"], 5000)
        self.assertEqual(result["average_price"], 20565)
        self.assertAlmostEqual(result["fill_ratio"], 2 / 3)

    def test_sell_two_levels(self):
        result = simulate(quote(), "Bán", 2500)
        self.assertEqual(result["average_price"], 20440)
        self.assertEqual(result["extra_cost"], 25000)
        self.assertGreater(result["impact_pct"], 0)

    def test_missing_volume_makes_simulation_unavailable(self):
        record = quote()
        del record["askVol3"]
        result = simulate(record, "Mua", 1000)
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["filled"])

    def test_zero_volume_level_can_have_no_price(self):
        record = quote()
        record.update(askVol1=0, askPrice1=None)
        result = simulate(record, "Mua", 1000)
        self.assertEqual(result["average_price"], 20550)
        self.assertEqual(result["impact_pct"], 0)

    def test_empty_side_has_no_average(self):
        record = quote()
        for i in (1, 2, 3):
            record[f"askVol{i}"] = 0
        result = simulate(record, "Mua", 1000)
        self.assertEqual(result["filled"], 0)
        self.assertIsNone(result["average_price"])

    def test_auction_price_is_not_simulated(self):
        for auction in ("ATO", "ATC"):
            with self.subTest(auction=auction):
                record = quote()
                record["askPrice1"] = auction
                self.assertEqual(simulate(record, "Mua", 1000)["status"], "unavailable")

    def test_invalid_order_and_crossed_book(self):
        for changes in ({"askPrice3": 20000}, {"bidPrice2": 20500}, {"bidPrice1": 21000}):
            with self.subTest(changes=changes):
                record = {**quote(), **changes}
                side = "Bán" if "bidPrice2" in changes else "Mua"
                self.assertEqual(simulate(record, side, 1000)["status"], "unavailable")

    def test_invalid_quantities(self):
        for q in (0, -1, 1.5, True, None, float("nan"), float("inf")):
            with self.subTest(quantity=q), self.assertRaises(ValueError):
                simulate(quote(), "Mua", q)

    def test_invalid_volumes_are_not_zero(self):
        for volume in (None, "abc", -1, True, .5, float("inf")):
            with self.subTest(volume=volume):
                record = {**quote(), "bidVol2": volume}
                self.assertIsNone(indicators(record)["bid"])

    def test_depth_value_and_spread(self):
        values = indicators(quote())
        self.assertEqual(values["ask"], 10000)
        self.assertEqual(values["ask_value"], 205650000)
        self.assertEqual(values["imbalance"], 0)
        self.assertAlmostEqual(values["spread"], .2442002442)

    def test_zero_depth_has_no_imbalance(self):
        record = quote()
        for side in ("bid", "ask"):
            for i in (1, 2, 3):
                record[f"{side}Vol{i}"] = 0
        self.assertIsNone(indicators(record)["imbalance"])

    def test_price_scale_invariance(self):
        original = quote()
        doubled = quote()
        for side in ("bid", "ask"):
            for i in (1, 2, 3):
                doubled[f"{side}Price{i}"] *= 2
        self.assertAlmostEqual(indicators(original)["spread"], indicators(doubled)["spread"])
        self.assertAlmostEqual(simulate(original, "Mua", 6000)["impact_pct"], simulate(doubled, "Mua", 6000)["impact_pct"])


class AnalyticsChecks(unittest.TestCase):
    def test_minute_sampling_preserves_whole_last_record(self):
        t = datetime(2026, 11, 2, 9, 0, tzinfo=VN_TIME)
        broken = {**quote(), "askVol3": None}
        rows = [{"id": 1, "received": t, "stock": quote()},
                {"id": 2, "received": t + timedelta(seconds=10), "stock": broken},
                {"id": 3, "received": t + timedelta(minutes=2), "stock": quote()}]
        samples = minute_samples(rows)
        self.assertEqual(len(samples), 2)
        self.assertTrue(samples["ask"].isna().iloc[0])
        self.assertEqual(summarize(samples)["valid_pct"], 50)

    def test_stale_or_partial_quotes_are_not_ranked(self):
        t = datetime(2026, 11, 2, 9, 2, tzinfo=VN_TIME)
        rows = {"ACB": [{"received": t, "stock": quote()}],
                "MBB": [{"received": t - timedelta(seconds=61), "stock": quote("MBB")}],
                "TCB": []}
        frame, anchor = compare_latest(rows, "Mua", 1000, 60)
        self.assertEqual(anchor, t)
        self.assertEqual(frame["Đủ điều kiện"].tolist(), [True, False, False])
        self.assertEqual(frame["Hạng tác động giá"].notna().sum(), 1)
        frame, _ = compare_latest(rows, "Mua", 15000, 60)
        self.assertFalse(frame["Đủ điều kiện"].any())


if __name__ == "__main__":
    unittest.main(verbosity=2)

