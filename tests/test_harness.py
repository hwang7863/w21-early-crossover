import unittest
from research.harness import plan, PRIORITIES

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
