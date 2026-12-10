import unittest
from datetime import date,timedelta
from itertools import product
from research.fundamentals import features
W=date(2026,11,30)
def row(q,p,**kw):
    a=dict(code='A',scope='CFS',verified=True,year=2026,quarter=q,receipt=str(q),available_on=W,operating_profit=p,revenue=100,currency='KRW',period_basis='standalone_quarter')
    a.update(kw);return a
class TestFundamentals(unittest.TestCase):
    def test_sign_grid(self):
        for a,b in product([None,-100,-1,0,1,100],repeat=2):
            expected=None if None in (a,b) else (a<0<b)
            self.assertEqual(features([row(2,a),row(3,b)],'A',W)['turnaround_qoq'],expected)
    def test_future(self):
        self.assertEqual(features([row(3,10),row(3,-10,receipt='9',available_on=W+timedelta(days=1))],'A',W)['operating_profit'],10)
    def test_currency(self):
        self.assertIsNone(features([row(2,-10,currency='USD'),row(3,10)],'A',W)['turnaround_qoq'])
    def test_cumulative(self):
        self.assertEqual(features([row(3,10,period_basis='cumulative')],'A',W)['status'],'unverified')
    def test_scope(self):
        self.assertIsNone(features([row(2,-10,scope='OFS'),row(3,10)],'A',W)['turnaround_qoq'])
    def test_invalid(self):
        self.assertIsNone(features([row(3,'-')],'A',W)['operating_profit'])
    def test_yoy(self):
        x=features([row(3,10),row(3,-5,year=2025,receipt='old')],'A',W)
        self.assertTrue(x['turnaround_yoy']);self.assertIsNone(x['operating_growth_yoy'])
if __name__=='__main__':unittest.main()


class TestDartBudget(unittest.TestCase):
    def test_budget_exhaustion(self):
        import os
        from research.dart_client import Budget
        os.environ["W21_TEST_BUDGET"] = "0"
        try:
            self.assertTrue(Budget("W21_TEST_BUDGET", 300).exhausted())
            del os.environ["W21_TEST_BUDGET"]
            self.assertFalse(Budget("W21_TEST_BUDGET", 300).exhausted())
        finally:
            os.environ.pop("W21_TEST_BUDGET", None)
