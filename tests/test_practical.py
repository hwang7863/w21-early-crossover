import unittest
from datetime import date,timedelta
from research import exploratory_practical as p, exploratory_next_rule as nr
class T(unittest.TestCase):
    def test_late_entry_is_next_open(self):
        d=[];x=date(2024,1,1)
        while len(d)<60:
            if x.weekday()<5:d.append(x)
            x+=timedelta(days=1)
        s=[dict(code="K:1",date=y,open=100+k,high=100+k,low=100+k,close=100+k,turnover=1) for k,y in enumerate(d)];pos={y:k for k,y in enumerate(d)}
        o=p.simulate(s,0,100,("weekly",.10),pos,d);net,e,x=p.LATE[("K:1",str(d[0]))]
        self.assertEqual(o["status"],"measured");self.assertEqual(e,str(d[1]));self.assertGreater(x,e)
        self.assertEqual(net,nr._sim(s,1,101,("weekly",.10),pos,d)["net"])
    def test_spread(self):
        r=[dict(code=str(k),entry="2022-01-03",exit="2022-02-01",net=.1 if k%2 else -.1) for k in range(40)]
        a=p.spread(r);self.assertLess(a["p5"],a["median"]+1e-9);self.assertLess(a["median"],a["p95"]+1e-9)
if __name__=="__main__":unittest.main()
