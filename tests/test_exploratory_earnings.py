import unittest
from research import exploratory_earnings as ee

def q(year,quarter,rev,op,avail,receipt="r"):
    return dict(code="000001",scope="CFS",year=year,quarter=quarter,revenue=rev,operating_profit=op,receipt=receipt+str(year)+str(quarter),
        available_on=avail,currency="KRW",period_basis="standalone_quarter",verified=False)

class TestEarnings(unittest.TestCase):
    def setUp(self):
        self.recs=[q(2023,3,100,10,"20231115"),q(2024,2,110,-5,"20240815"),q(2024,3,120,12,"20241115")]
        self.look=ee.earnings_lookup(self.recs)
    def test_point_in_time(self):
        before=self.look("000001","20241114");after=self.look("000001","20241115")
        self.assertEqual((before["year"],before["quarter"]),(2024,2))
        self.assertEqual(ee.classify(after),"improving")      # yoy up and qoq turnaround
    def test_not_improving_and_unknown(self):
        recs=[q(2023,3,100,10,"20231115"),q(2024,3,90,8,"20241115")]
        self.assertEqual(ee.classify(ee.earnings_lookup(recs)("000001","20241201")),"not_improving")
        self.assertIsNone(self.look("999999","20241201"))
        self.assertIsNone(ee.classify(None))
if __name__=="__main__":unittest.main()

class TestStale(unittest.TestCase):
    def test_old_quarter_is_unknown(self):
        look=ee.earnings_lookup([q(2023,3,100,10,"20231115"),q(2024,3,120,12,"20241115")])
        self.assertIsNotNone(look("000001","20250301"))
        self.assertIsNone(look("000001","20250601"))
