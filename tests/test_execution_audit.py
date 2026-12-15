import unittest
from research.execution_audit import gap_of
class T(unittest.TestCase):
    def test_gap(self):
        s=[dict(open=100,close=100),dict(open=130,close=125)]
        self.assertAlmostEqual(gap_of(s,1),0.30);self.assertIsNone(gap_of(s,0))
