import unittest
from datetime import date,timedelta
from research import exploratory_close_bet as m
D=[x for k in range(120) for x in [date(2023,1,2)+timedelta(days=k)] if x.weekday()<5]
def S(**ch):
    s=[dict(code="KOSDAQ:000010",date=d,open=100.,high=101.,low=99.,close=100.,turnover=5e9) for d in D]
    for k,v in ch.items():s[int(k[1:])].update(v)
    return s
def run(s):return m.collect(s,D,{},"2023-01-01","2023-12-31",{(x["code"],str(x["date"])) for x in s})
class T(unittest.TestCase):
    def test_sales(self):
        t=m.trade(100,dict(open=104,high=112,low=95,close=97));self.assertAlmostEqual(t["open"],1.04*.995-1);self.assertAlmostEqual(t["close"],.97*.995-1);self.assertAlmostEqual(t["t10"],1.1*.995-1)
        self.assertAlmostEqual(m.trade(100,dict(open=115,high=116,low=95,close=97))["t10"],1.15*.995-1)
        self.assertAlmostEqual(m.trade(100,dict(open=104,high=109,low=95,close=97))["t10"],.97*.995-1)
    def test_event_free_and_limit(self):
        v,_=run(S(x30=dict(close=125.,high=128.),x31=dict(open=130.)));self.assertEqual(len(v),1);self.assertFalse(v[0]["limit"]);self.assertAlmostEqual(v[0]["open"],130/125*.995-1)
        v,_=run(S(x30=dict(close=130.,high=130.)));self.assertTrue(v[0]["limit"])
    def test_price_break_gate_and_turnover(self):
        self.assertEqual(run(S(x30=dict(close=200.,high=200.)))[0],[]);self.assertEqual(run(S(x30=dict(close=125.,high=128.,turnover=1e9)))[0],[])
        s=S(x30=dict(close=125.,high=128.));self.assertEqual(m.collect(s,D,{},"2023-01-01","2023-12-31",set())[0],[])
    def test_halt_kept_and_last_day_counted(self):
        s=S(x30=dict(close=125.,high=128.));del s[31];v,_=run(s);self.assertTrue(v[0]["halted"])
        s=S();s[-1].update(close=125.,high=128.);self.assertEqual(run(s),([],1))
if __name__=="__main__":unittest.main()
