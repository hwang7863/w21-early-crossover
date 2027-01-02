import unittest
from datetime import date,timedelta
from research import war_check as w
class T(unittest.TestCase):
    def setUp(self):
        self.cal=[d for d in(date(2026,1,1)+timedelta(days=k) for k in range(140)) if d.weekday()<5];self.pos={d:i for i,d in enumerate(self.cal)}
    def s(self,after):
        return [dict(date=d,open=100 if i<=40 else after(i)[0],high=100 if i<=40 else max(after(i)),low=100 if i<=40 else min(after(i)),close=100 if i<=40 else after(i)[1],turnover=1e10,listed_shares=1e9) for i,d in enumerate(self.cal)]
    def test_gap_is_kept_apart_from_what_a_buyer_could_get(self):
        x=w.measure(self.s(lambda i:(120,114)),self.cal[40],self.cal,self.pos)
        self.assertAlmostEqual(x["gap"],.2);self.assertAlmostEqual(x["day1"],.14);self.assertAlmostEqual(x["open_d5"],-.05);self.assertIsNotNone(x["trade"]);self.assertLess(x["trade"],0)
    def test_break_halt_or_wrong_day_is_dropped(self):
        self.assertIsNone(w.measure(self.s(lambda i:(20,20)),self.cal[40],self.cal,self.pos))
        s=self.s(lambda i:(101,101));self.assertIsNone(w.measure(s[:41]+s[42:],self.cal[40],self.cal,self.pos));self.assertIsNone(w.measure(s,self.cal[40]+timedelta(days=400),self.cal,self.pos))
    def test_eligibility_ignores_the_future(self):
        s=[dict(x,close=x["close"]*50,open=x["open"]*50) for x in self.s(lambda i:(100,100))];d=self.cal[65]
        self.assertEqual(w.eligible(s,d),w.eligible(s[:66],d));self.assertFalse(w.eligible([dict(x,listed_shares=1) for x in s],d))
if __name__=="__main__":unittest.main()
