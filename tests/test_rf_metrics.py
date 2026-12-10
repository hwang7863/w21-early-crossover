import unittest

try:
    from research.rf_model import period_of, selection_metrics, score
except ImportError:  # numpy/scikit-learn are installed only in the RF workflow
    period_of = None


@unittest.skipIf(period_of is None, "numpy/scikit-learn not installed")
class TestRfMetrics(unittest.TestCase):
    def test_periods_follow_protocol(self):
        self.assertEqual(period_of("2021-11"), "outside_research_window")
        self.assertEqual(period_of("2021-12"), "development")
        self.assertEqual(period_of("2023-12"), "development")
        self.assertEqual(period_of("2024-06"), "validation")
        self.assertEqual(period_of("2025-01"), "holdout_exposed")
        self.assertEqual(period_of("2026-12"), "outside_research_window")

    def test_selection_metrics_order_by_exit(self):
        events = [
            dict(net=0.2, y=1, exit="2024-01-10"),
            dict(net=-0.1, y=0, exit="2024-01-03"),
            dict(net=-0.15, y=0, exit="2024-01-20"),
            dict(net=0.05, y=0, exit="2024-01-25"),
        ]
        m = selection_metrics(events)
        self.assertEqual(m["positive_ev_count"], 4)
        self.assertAlmostEqual(m["positive_ev_realized_mean"], 0.0)
        self.assertAlmostEqual(m["positive_ev_win_rate"], 0.5)
        self.assertAlmostEqual(m["positive_ev_payoff_ratio"], 0.125 / 0.125)
        # Equity by exit date: -0.10, +0.10, -0.05, 0.00 -> peak 0.10, trough -0.05 -> 0.15; start 0 -> -0.10 also 0.10.
        self.assertAlmostEqual(m["positive_ev_unit_stake_drawdown"], 0.15)

    def test_empty_inputs(self):
        self.assertEqual(selection_metrics([])["positive_ev_count"], 0)
        self.assertEqual(score([]), dict(n=0))

    def test_score_selects_positive_ev(self):
        ps = [
            dict(p=0.6, y=1, net=0.2, ev=0.05, exit="2024-02-01"),
            dict(p=0.1, y=0, net=-0.05, ev=-0.02, exit="2024-02-02"),
        ]
        s = score(ps)
        self.assertEqual(s["positive_ev_count"], 1)
        self.assertAlmostEqual(s["all_events_realized_mean"], 0.075)
        self.assertAlmostEqual(s["brier"], (0.16 + 0.01) / 2)


if __name__ == "__main__":
    unittest.main()
