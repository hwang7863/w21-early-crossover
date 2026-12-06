import unittest
from research.core_quarter import standalone

class QuarterTests(unittest.TestCase):
    def setUp(self):
        self.base=dict(corp_code="001",year=2025,scope="CFS",currency="KRW",account="revenue",version_group="checked",period_basis="cumulative")
    def test_cumulative(self):
        self.assertEqual(standalone(dict(self.base,quarter=2,amount="250"),dict(self.base,quarter=1,amount="100")),150)
    def test_scope_mismatch(self):
        self.assertIsNone(standalone(dict(self.base,quarter=2,amount=250),dict(self.base,quarter=1,amount=100,scope="OFS")))
    def test_missing_prior(self):
        self.assertIsNone(standalone(dict(self.base,quarter=3,amount=250)))
    def test_negative(self):
        self.assertEqual(standalone(dict(self.base,quarter=2,amount=10),dict(self.base,quarter=1,amount=20)),-10)
    def test_unknown_version(self):
        self.assertIsNone(standalone(dict(self.base,quarter=2,amount=250,version_group=None),dict(self.base,quarter=1,amount=100,version_group=None)))
    def test_standalone(self):
        self.assertEqual(standalone(dict(self.base,quarter=4,amount="1,000",period_basis="standalone_quarter")),1000)
