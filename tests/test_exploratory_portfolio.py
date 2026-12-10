import unittest
from datetime import date, timedelta
from research.exploratory_portfolio import trade_path, simulate, metrics


def bars(code, closes, start=date(2024, 1, 1)):
    days = [start + timedelta(days=i) for i in range(len(closes))]
    return days, {(code, d): dict(open=c, high=c * 1.01, low=c * .99, close=c) for d, c in zip(days, closes)}


class TestExploratoryPortfolio(unittest.TestCase):
    def test_target_and_stop_paths(self):
        days, p = bars("A", [100, 110, 125, 130])
        i, net, why = trade_path("A", 0, days, p, .20, None, 30, cost=0)
        self.assertEqual((i, why), (2, "target_gap"))  # opens at 125, above the 120 target
        self.assertAlmostEqual(net, .25)
        days, p = bars("A", [100, 110, 119, 130])
        p["A", days[2]]["high"] = 121
        i, net, why = trade_path("A", 0, days, p, .20, None, 30, cost=0)
        self.assertEqual((i, why), (2, "target"))
        self.assertAlmostEqual(net, .20)
        days, p = bars("B", [100, 95, 90, 80])
        i, net, why = trade_path("B", 0, days, p, .20, .07, 30, cost=0)
        self.assertEqual((i, why), (2, "stop_gap"))  # opens at 90, below the 93 stop
        self.assertAlmostEqual(net, -.10)
        days, p = bars("B", [100, 95, 94, 80])
        p["B", days[2]]["low"] = 92
        i, net, why = trade_path("B", 0, days, p, .20, .07, 30, cost=0)
        self.assertEqual((i, why), (2, "stop"))
        self.assertAlmostEqual(net, -.07)

    def test_horizon_past_data_not_opened(self):
        days, p = bars("A", [100, 101, 102])
        self.assertIsNone(trade_path("A", 0, days, p, .20, None, 30))

    def test_missing_bar_forces_exit(self):
        days, p = bars("A", [100, 101, 102, 103])
        del p["A", days[2]]
        i, net, why = trade_path("A", 0, days, p, .20, None, 30, cost=0)
        self.assertEqual((i, why), (1, "forced_missing_bar"))
        self.assertAlmostEqual(net, .01)

    def test_cash_constraint_and_compounding(self):
        days = [date(2024, 1, 1) + timedelta(days=i) for i in range(40)]
        p = {}
        for code in ("A", "B", "C"):
            for k, d in enumerate(days):
                c = 100 * (1.05 ** k) if code != "C" else 100
                p[code, d] = dict(open=c, high=c, low=c, close=c)
        sig = [dict(code=c, week=days[0] - timedelta(days=1)) for c in ("A", "B", "C")]
        r = simulate(sig, days, p, "t20_nostop_h30", 2, initial=1000)
        self.assertEqual(r["skipped"]["capacity"], 1)
        self.assertEqual(len(r["trades"]), 2)
        m = metrics(r, days, initial=1000)
        self.assertGreater(m["final_value"], 1000)
        self.assertLess(m["final_value"], 1000 * 1.25)


if __name__ == "__main__":
    unittest.main()
