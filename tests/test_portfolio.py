import unittest
from datetime import date,timedelta
from research.portfolio import simulate

class PortfolioTest(unittest.TestCase):
    def fixture(self):
        days=[date(2023,1,2)+timedelta(days=i) for i in range(3)]
        rows=[dict(code=c,date=d,open=100,high=110,low=90,close=p,tradable=True,quality="ok_adjusted",price_basis="verified_adjusted",adjustment_source="synthetic fixture only") for c in ("A","B") for d,p in zip(days,(100,90,110))]
        signals=[dict(code=c,week=days[0]-timedelta(days=1)) for c in ("A","B")]
        return signals,rows,days
    def test_cash_and_drawdown(self):
        a,b,c=self.fixture()
        r=simulate(a,b,c,initial=1000,max_positions=1,calendar_verified=True,hold=3,cost=0)
        self.assertAlmostEqual(r["metrics"]["total_return"],.1)
        self.assertAlmostEqual(r["metrics"]["mdd"],.1)
        self.assertEqual(r["skipped"]["capacity"],1)
        self.assertEqual(r["metrics"]["trades"],1)
    def test_missing_held_price_blocks(self):
        a,b,c=self.fixture()
        b=[x for x in b if not (x["code"]=="A" and x["date"]==c[1])]
        r=simulate(a,b,c,initial=1000,max_positions=1,calendar_verified=True,hold=3,cost=0)
        self.assertIsNone(r["metrics"])
    def test_unverified_calendar_blocks(self):
        a,b,c=self.fixture()
        with self.assertRaises(ValueError):simulate(a,b,c,initial=1000,max_positions=1)
    def test_unverified_prices_block(self):
        a,b,c=self.fixture()
        b[0]["price_basis"]="raw"
        with self.assertRaises(ValueError):simulate(a,b,c,initial=1000,max_positions=1,calendar_verified=True)
