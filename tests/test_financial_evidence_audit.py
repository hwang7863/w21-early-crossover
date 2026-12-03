from datetime import date
import unittest

from research.financial_evidence_audit import audit, next_reviewed_session, reviewed_days


class FinancialEvidenceAuditTests(unittest.TestCase):
    def test_skips_receipt_day_and_requires_evidence_for_intervening_days(self):
        friday = date(2025, 5, 9)
        saturday = date(2025, 5, 10)
        sunday = date(2025, 5, 11)
        monday = date(2025, 5, 12)
        days = {friday: "session", saturday: "closed", monday: "session"}
        self.assertIsNone(next_reviewed_session(friday, days))
        days[sunday] = "closed"
        self.assertEqual(next_reviewed_session(friday, days), "2025-05-12")

    def test_only_allow_reviewed_dates_with_sources(self):
        data = {"dates": [
            {"date": "2025-05-09", "status": "session", "reviewed": True},
            {"date": "2025-05-12", "status": "session", "reviewed": False, "source_url": "https://example.com"},
        ]}
        self.assertEqual(reviewed_days(data), {})

    def test_links_correction_at_its_receipt_date_and_keeps_it_ineligible(self):
        receipt = "20250512000001"
        name = "[기재정정]분기보고서 (2025.03)"
        item = {
            "status": "candidate_same_receipt_yoy", "received": "20250512",
            "corp_code": "00000001", "report_name": name,
        }
        review = {"comparative_checks": {"CFS": {receipt: item}, "OFS": {receipt: item}}}
        filing = {
            "rcept_no": receipt, "rcept_dt": "20250512", "corp_code": "00000001", "report_nm": name,
        }
        archive = dict(item, receipt=receipt, archive_sha256="a" * 64, members=[{"name": "example.xbrl"}])
        evidence = {"dates": [{"date": "2025-05-13", "status": "session", "reviewed": True,
                              "source_url": "https://example.com"}]}
        report = audit(review, {receipt: filing}, {receipt: archive}, evidence)
        row = report["receipts"][receipt]
        self.assertEqual(report["counts"]["receipts"], 1)
        self.assertEqual(row["scopes"], ["CFS", "OFS"])
        self.assertTrue(row["correction"])
        self.assertEqual(row["calendar_next_session"], "2025-05-13")
        self.assertTrue(row["viewer_url"].endswith(receipt))
        self.assertFalse(row["historical_eligible"])

        filing["rcept_dt"] = "20250509"
        mismatch = audit(review, {receipt: filing}, {receipt: archive}, evidence)
        self.assertIsNone(mismatch["receipts"][receipt]["calendar_next_session"])
