import unittest
from datetime import date, timedelta
from research.ingest import decode_snapshot
from research.price_adjustment import events_for, adjusted_closes, discontinuities, analyze, signed_change


def day(i):
    return date(2024, 1, 1) + timedelta(days=i)


def row(i, close, change, shares, rate=None):
    return dict(code="A", date=day(i), close=close, krx_change=change, krx_change_rate=rate, listed_shares=shares)


class TestPriceAdjustment(unittest.TestCase):
    def test_split_verified_and_adjusted(self):
        # 1:5 split on day 2: previous close 10000, base 2000, close 2100.
        s = [row(0, 10000, 0, 100), row(1, 10000, 0, 100), row(2, 2100, 100, 500), row(3, 2000, -100, 500)]
        ev, stats = events_for(s)
        self.assertEqual(len(ev), 1)
        self.assertAlmostEqual(ev[0]["factor"], .2)
        self.assertEqual(ev[0]["kind"], "verified_base_and_shares")
        self.assertEqual(stats, dict(checked=3, normal=2, missing_fields=0))
        adj = adjusted_closes(s, ev)
        self.assertEqual(adj, [2000, 2000, 2100, 2000])
        self.assertEqual(discontinuities(s, [x["close"] for x in s]), [str(day(2))])
        self.assertEqual(discontinuities(s, adj), [])

    def test_rights_issue_base_only(self):
        s = [row(0, 10000, 0, 100), row(1, 9300, 0, 100)]  # base reset to 9300 without share change yet
        ev, _ = events_for(s)
        self.assertEqual(ev[0]["kind"], "base_only_shares_unchanged")

    def test_genuine_crash_not_explained(self):
        s = [row(0, 10000, 0, 100), row(1, 6000, -4000, 100)]
        ev, _ = events_for(s)
        self.assertEqual(ev, [])
        r = analyze([dict(x) for x in s])
        self.assertEqual(r["raw_flagged_stocks"], 1)
        self.assertEqual(r["adjusted_flagged_stocks"], 1)
        self.assertEqual(r["raw_discontinuities_explained"], 0)

    def test_missing_fields_and_unsigned_change(self):
        s = [row(0, 10000, 0, 100), row(1, 9000, None, 100)]
        _, stats = events_for(s)
        self.assertEqual(stats["missing_fields"], 1)
        self.assertEqual(signed_change(dict(krx_change=500, krx_change_rate=-5.0)), -500)

    def test_decode_keeps_optional_fields(self):
        import json
        payload = json.dumps([dict(BAS_DD="20240102", ISU_CD="005930", ISU_NM="X", TDD_OPNPRC="1,000", TDD_HGPRC="1,100",
                                   TDD_LWPRC="900", TDD_CLSPRC="1,050", ACC_TRDVAL="10", CMPPREVDD_PRC="-50",
                                   FLUC_RT="-4.55", LIST_SHRS="1,000")])
        r = list(decode_snapshot("KOSPI", "20240102", payload, 1))[0]
        self.assertEqual((float(r["krx_change"]), float(r["listed_shares"])), (-50.0, 1000.0))
        payload = json.dumps([dict(BAS_DD="20240102", ISU_CD="005930", TDD_OPNPRC="1", TDD_HGPRC="1",
                                   TDD_LWPRC="1", TDD_CLSPRC="1", ACC_TRDVAL="1")])
        r = list(decode_snapshot("KOSPI", "20240102", payload, 1))[0]
        self.assertIsNone(r["krx_change"])
        self.assertEqual(r["quality"], "ok_raw")


class TestClassification(unittest.TestCase):
    def test_tiny_drift_is_not_verified(self):
        s = [row(0, 500, 0, 100), row(5, 505, 4, 100)]
        index = {day(i): i for i in range(6)}
        ev, _ = events_for(s, index)
        self.assertEqual(ev[0]["kind"], "gap_quote_drift")
        self.assertEqual(ev[0]["untraded_sessions_between"], 4)
        self.assertEqual(adjusted_closes(s, ev), [500, 505])
        ev, _ = events_for(s)  # without calendar: no gap info, shares unchanged -> single source
        self.assertEqual(ev[0]["kind"], "base_only_shares_unchanged")

    def test_share_change_required_for_verified(self):
        s = [row(0, 10000, 0, 100), row(1, 10150, 100, 100)]  # factor 1.005, shares unchanged
        ev, _ = events_for(s, {day(0): 0, day(1): 1})
        self.assertEqual(ev[0]["kind"], "base_only_shares_unchanged")


if __name__ == "__main__":
    unittest.main()


class TestApplyFactors(unittest.TestCase):
    def test_backward_adjustment_only_before_event(self):
        from research.price_adjustment import apply_factors
        rows = [dict(code="A", date=day(i), open=c, high=c, low=c, close=c, turnover=1.0) for i, c in enumerate([10000, 10000, 2000, 2100])]
        rows.append(dict(code="B", date=day(0), open=5, high=5, low=5, close=5, turnover=1.0))
        factors = [dict(code="A", date=str(day(2)), factor=.2, kind="verified_base_and_shares"),
                   dict(code="A", date=str(day(3)), factor=.5, kind="gap_quote_drift")]
        self.assertEqual(apply_factors(rows, factors), 2)
        self.assertEqual([round(r["close"], 6) for r in rows[:4]], [2000, 2000, 2000, 2100])
        self.assertEqual(rows[0]["turnover"], 1.0)
        self.assertEqual(rows[4]["close"], 5)

    def test_price_basis_env(self):
        import os
        from research.price_adjustment import price_basis
        old = os.environ.pop("W21_PRICE_BASIS", None)
        try:
            self.assertEqual(price_basis(), "raw")
            os.environ["W21_PRICE_BASIS"] = "bogus"
            with self.assertRaises(ValueError):
                price_basis()
        finally:
            os.environ.pop("W21_PRICE_BASIS", None)
            if old is not None:
                os.environ["W21_PRICE_BASIS"] = old
