import unittest
from datetime import date, timedelta
from research.exits import simulate
from research.exploratory_exits import run_policies, policies, metrics, period_of


class TestExploratoryExits(unittest.TestCase):
    def setUp(self):
        start = date(2024, 1, 1)
        self.cal = [start + timedelta(days=i) for i in range(80) if (start + timedelta(days=i)).weekday() < 5]
        self.prices = {}
        p = 100.0
        for i, d in enumerate(self.cal):
            p *= 0.99 if i < 20 else 1.02
            self.prices["A", d] = dict(open=p, high=p * 1.03, low=p * 0.95, close=p, tradable=True)

    def test_window_matches_full_calendar(self):
        sig = dict(code="A", week=self.cal[4])
        got = run_policies(sig, self.cal, self.prices)
        self.assertEqual(len(got), len(policies()))
        for name, t, s, h in policies():
            self.assertEqual(got[name], simulate(sig, self.cal, self.prices, hold=h, target=t, stop=s, cost=.005))

    def test_stop_and_metrics(self):
        got = run_policies(dict(code="A", week=self.cal[2]), self.cal, self.prices)
        self.assertEqual(got["t20_s7_h30"]["reason"], "stop")
        m = metrics([got["t20_s7_h30"], dict(status="unresolved_execution")])
        self.assertEqual((m["measured"], m["unresolved"], m["stop_rate"]), (1, 1, 1.0))
        self.assertEqual(metrics([]), dict(measured=0, unresolved=0))

    def test_periods(self):
        self.assertEqual(period_of(date(2023, 12, 29)), "development")
        self.assertEqual(period_of(date(2024, 3, 1)), "validation")
        self.assertEqual(period_of(date(2026, 11, 27)), "holdout_exposed")


if __name__ == "__main__":
    unittest.main()
