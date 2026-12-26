import unittest
from datetime import date,timedelta
from research import exploratory_new_listing as m
days=[date(2023,1,2)+timedelta(days=k) for k in range(220)];days=[d for d in days if d.weekday()<5]
def S(c,i,f=lambda k:100.0):return [dict(code=c,date=d,open=f(k),high=f(k),low=f(k),close=f(k),turnover=1) for k,d in enumerate(days[i:])]
class T(unittest.TestCase):
    def test_new_listing_filter(self):
        by={"KOSDAQ:0010":S("a",30),"KOSDAQ:0020":S("b",0),"KOSPI:0020":S("c",40),"KOSDAQ:0030":S("d",30),"KOSDAQ:0045":S("e",30)}
        n={"KOSDAQ:0010":"가","KOSDAQ:0020":"나","KOSPI:0020":"나","KOSDAQ:0030":"다스팩1호","KOSDAQ:0045":"마우"}
        self.assertEqual(m.new_listings(by,days,n,"2023-01-01","2023-12-31"),["KOSDAQ:0010"])
    def test_outcome(self):
        pos={d:k for k,d in enumerate(days)}
        o=m.outcome(S("a",0,lambda k:100+2.0*k),0,100,pos,days);self.assertTrue(o["doubled"]);self.assertFalse(o["halved"]);self.assertAlmostEqual(o["h20"],1.4*.995-1);self.assertAlmostEqual(o["house"],1.22*.995-1)   # opens above the target: filled at that open
        self.assertIsNone(m.outcome(S("a",len(days)-50),0,100,pos,days))
    def test_new_high(self):
        s=S("a",0,lambda k:200.0 if k==0 else 100.0)
        self.assertIsNone(m.new_high_entry(s))
        for x,t in ((s[10],1),(s[40],3)):x.update(high=210.0,close=205.0 if t==3 else 150.0,turnover=t)
        self.assertIsNone(m.new_high_entry(s))
        s[40].update(high=230.0,close=220.0);self.assertEqual(m.new_high_entry(s),41)
if __name__=="__main__":unittest.main()
