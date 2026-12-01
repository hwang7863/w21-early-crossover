import unittest
from datetime import date,timedelta
from research.exits import simulate
from research.event_returns import event_return

class TestExits(unittest.TestCase):
    def setUp(self):
        self.s={"week":date(2025,1,3),"code":"A"}
        self.days=[self.s["week"]+timedelta(days=i) for i in range(1,30) if (self.s["week"]+timedelta(days=i)).weekday()<5][:20]
        self.p={("A",d):dict(open=100,high=105,low=95,close=100,tradable=True) for d in self.days}
    def test_time_crosscheck(self):
        self.p["A",self.days[-1]]["close"]=104
        a=simulate(self.s,self.days,self.p)
        b=event_return(self.s,self.days,self.p)
        self.assertAlmostEqual(a["net"],b["net"])
        self.assertAlmostEqual(a["net"],.0348)
    def test_target(self):
        self.p["A",self.days[2]]["high"]=125
        a=simulate(self.s,self.days,self.p,target=.2)
        self.assertEqual(a["sessions"],3)
        self.assertAlmostEqual(a["net"],.2)
    def test_ambiguous(self):
        self.p["A",self.days[2]].update(high=135,low=80)
        a=simulate(self.s,self.days,self.p,target=.2,stop=.1)
        self.assertTrue(a["ambiguous"])
        self.assertAlmostEqual(a["net"],-.1)
    def test_gap(self):
        self.p["A",self.days[2]].update(open=80,high=85,low=75,close=82)
        a=simulate(self.s,self.days,self.p,stop=.1)
        self.assertEqual(a["reason"],"stop_gap")
        self.assertAlmostEqual(a["net"],-.204)
    def test_missing(self):
        del self.p["A",self.days[2]]
        self.assertEqual(simulate(self.s,self.days,self.p)["status"],"unresolved_execution")
    def test_early_exit_before_missing(self):
        self.p["A",self.days[0]]["high"]=125
        del self.p["A",self.days[2]]
        self.assertEqual(simulate(self.s,self.days,self.p,target=.2)["status"],"measured")
if __name__=="__main__": unittest.main()
