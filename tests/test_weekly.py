import unittest
from datetime import date,timedelta
from research.weekly import weekly,signal
class TestWeekly(unittest.TestCase):
    def test_ohlc(self):
        d=date(2026,1,5)
        cal=[d+timedelta(days=i) for i in range(5)]
        rows=[dict(date=t,code='A',open=10+i,high=12+i,low=9+i,close=11+i,turnover=100) for i,t in enumerate(cal)]
        b=weekly(rows,cal,cal[-1])['A'][0]
        self.assertEqual((b['open'],b['high'],b['low'],b['close'],b['turnover']),(10,16,9,15,500))
        self.assertEqual(weekly(rows[:-1],cal,cal[-1]),{})
        self.assertEqual(weekly(rows,cal,cal[-2]),{})
    def test_signal(self):
        d=date(2025,1,3)
        prices=[100]*5+[90]*5+[70]*5+[50]*6+[55,60,65,70,75]
        b=[dict(week=d+timedelta(weeks=i),close=p,high=p,low=p,turnover=100) for i,p in enumerate(prices)]
        for n in (20,21):
            s=signal(b,n)
            self.assertAlmostEqual(s['sma5'],65)
            self.assertAlmostEqual(s['sma_medium'],sum(prices[-n:])/n)
            self.assertTrue(s['base_reversal'])
            self.assertTrue(s['research_only'])
        self.assertIsNone(signal(b[:-2]+b[-1:],20))
if __name__=='__main__': unittest.main()
