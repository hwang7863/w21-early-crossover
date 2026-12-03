import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from research.harness import PRIORITIES, collection_progress, plan

class HarnessTests(unittest.TestCase):
    def test_missing_evidence_blocks(self):
        r = plan({}, True)
        self.assertEqual(r["state"], "blocked")
        self.assertEqual(len(r["pending"]), len(PRIORITIES))
    def test_failed_tests_first(self):
        self.assertEqual(plan({}, False)["next_task"]["gate"], "unit_tests")
    def test_all_gates_never_auto_unlock(self):
        r = plan({"gates": {k: {"passed": True} for k, _, _ in PRIORITIES}}, True)
        self.assertEqual(r["state"], "review_required")
        self.assertFalse(r["holdout_authorized"])
        self.assertFalse(r["production_authorized"])
    def test_truthy_is_not_evidence(self):
        self.assertEqual(plan({"gates": {PRIORITIES[0][0]: {"passed": "true"}}}, True)["state"], "blocked")

    def test_collection_progress_reports_latest_published_evidence(self):
        with TemporaryDirectory() as directory:
            status = Path(directory)
            pilot = status / "recent_pilot"
            pilot.mkdir()
            (status / "latest.json").write_text(json.dumps({
                "markets": [{"market": "KOSPI", "oldest": "20250311", "days": 423}],
            }))
            (status / "industry_mapping.json").write_text(json.dumps({
                "membership": {"005930": {}, "000660": {}},
                "mapped_count": 3,
                "universe_count": 4,
                "retryable_count": 1,
            }))
            (pilot / "historical_fact_review.json").write_text(json.dumps({
                "check_counts": {"candidate_quarter_pair": 3},
                "historical_eligible": False,
            }))
            report = collection_progress(status)
        self.assertEqual(report["prices"]["markets"]["KOSPI"]["oldest"], "20250311")
        self.assertEqual(report["current_industries"]["mapped_count"], 2)
        self.assertEqual(report["current_industries"]["coverage"], 0.5)
        self.assertEqual(report["financial_pilot"]["consolidated_check_counts"]["candidate_quarter_pair"], 3)
        self.assertFalse(report["financial_pilot"]["historical_eligible"])

    def test_collection_progress_preserves_missing_evidence(self):
        with TemporaryDirectory() as directory:
            status = Path(directory)
            (status / "industry_mapping.json").write_text("invalid JSON")
            report = collection_progress(status)
        self.assertEqual(report["prices"]["markets"], {})
        self.assertIsNone(report["current_industries"]["coverage"])
        self.assertIsNone(report["financial_pilot"]["historical_eligible"])
