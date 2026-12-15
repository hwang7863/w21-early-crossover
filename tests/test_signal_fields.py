import unittest
from datetime import date,timedelta
from research.signal_fields import rs_table,weekly_fields,liquidity20,earnings_accel

class T(unittest.TestCase):
    def test_rs_rank(self):
        cal=[date(2020,1,1)+timedelta(days=i) for i in range(260)]
        by={f"KOSDAQ:{k}":[dict(date=d,close=100*(1+k*0.001*i)) for i,d in enumerate(cal)] for k in range(3)}
        t=rs_table(by,cal,cal[-1])
        self.assertEqual(t["KOSDAQ:0"],0.0);self.assertEqual(t["KOSDAQ:2"],100.0)
        self.assertEqual(rs_table(by,cal,cal[100]),{})
    def test_weekly(self):
        b=[dict(week=i,high=11,low=10,close=10,turnover=100) for i in range(30)]
        b[29]=dict(week=29,high=13,low=11,close=12,turnover=300)
        f=weekly_fields(b,29)
        self.assertAlmostEqual(f["extension"],0.2);self.assertAlmostEqual(f["rest_depth"],1/11)
        self.assertAlmostEqual(f["tight3"],0.2);self.assertAlmostEqual(f["dryup"],1.0);self.assertAlmostEqual(f["rebreak_volume"],3.0)
        self.assertEqual(weekly_fields(b,10),{})
    def test_liquidity(self):
        s=[dict(date=i,turnover=i) for i in range(30)]
        self.assertEqual(liquidity20(s,29),sum(range(10,30))/20);self.assertIsNone(liquidity20(s,5))
    def test_accel(self):
        r=lambda y,q,op,av="20260101",sc="CFS":dict(code="1",scope=sc,year=y,quarter=q,operating_profit=op,available_on=av)
        recs=[r(2025,2,10),r(2025,3,10),r(2026,2,12),r(2026,3,20)]
        self.assertTrue(earnings_accel(recs,"1","20260201"))
        recs[-1]=r(2026,3,20,"20261201")   # not yet available -> latest is 2026Q2, prior 2026Q1 missing
        self.assertIsNone(earnings_accel(recs,"1","20260201"))
        self.assertFalse(earnings_accel([r(2025,2,10),r(2025,3,10),r(2026,2,20),r(2026,3,11)],"1","20260201"))

class PopSettle(unittest.TestCase):
    def test_owner_case(self):
        from research.signal_fields import pop_settle
        b=[dict(high=110,low=100,close=105) for _ in range(30)]
        b[25]=dict(high=120,low=80,close=90)     # base 80
        b[27]=dict(high=130,low=110,close=125)   # first rise, peak 130
        b[28]=dict(high=125,low=104,close=106)   # settles to 104
        b[29]=dict(high=118,low=108,close=117)   # re-break week
        f=pop_settle(b,29)
        self.assertAlmostEqual(f["pop"],130/80-1);self.assertAlmostEqual(f["pullback"],1-104/130)
        self.assertAlmostEqual(f["above_settle"],117/104-1);self.assertAlmostEqual(f["from_base"],117/80-1)
        self.assertEqual(pop_settle(b,10),{})

class Calm(unittest.TestCase):
    def test_calm(self):
        from research.signal_fields import calm_trend
        s=[dict(date=k,close=100*(1.001**k)) for k in range(80)]
        b=[dict(close=100+i) for i in range(30)]
        f=calm_trend(s,79,b,29);self.assertTrue(f["calm_trend"]);self.assertLess(f["volatility60"],0.01)
        s2=[dict(date=k,close=100*(1.1 if k%2 else 1)) for k in range(80)]
        self.assertFalse(calm_trend(s2,79,b,29)["calm_trend"])
