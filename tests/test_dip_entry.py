import unittest
from datetime import date,timedelta
from research import exploratory_dip_entry as d
def series(n=200):
    out=[];day=date(2023,1,2)
    while len(out)<n:
        if day.weekday()<5:out.append(dict(code="KOSPI:000001",date=day,open=100.0,high=101.0,low=99.0,close=100.0,turnover=5e9))
        day+=timedelta(days=1)
    return out
class T(unittest.TestCase):
    def test_event_and_fill(self):
        s=series();i=180
        s[i]=dict(s[i],close=110.0,high=111.0,turnover=2e10)
        s[i+1]=dict(s[i+1],open=109.0,high=110.0,low=107.5,close=108.0)
        gate={(x["code"],str(x["date"])) for x in s}
        ev=list(d.events(s,gate));self.assertEqual([e[0] for e in ev],[i])
        self.assertEqual(d.fill(s,i,.02),(i+1,107.8))
        self.assertEqual(d.fill(s,i,.05)[0],i+2)
    def test_no_event_without_volume(self):
        s=series();s[180]=dict(s[180],close=110.0)
        self.assertEqual(list(d.events(s,{(x["code"],str(x["date"])) for x in s})),[])
if __name__=="__main__":unittest.main()
