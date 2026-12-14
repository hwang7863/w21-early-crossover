import unittest
from research.exploratory_market import states,evaluate,RULES

class TestStates(unittest.TestCase):
    def test_means(self):
        lv=[100+i for i in range(260)];st=states(lv,[1.0]*260)
        self.assertIsNone(st[10]["M1"]);self.assertTrue(st[100]["M1"]);self.assertTrue(st[250]["M2"]);self.assertTrue(st[100]["M3"])
        self.assertIsNone(st[150]["M2"])
    def test_distribution_days(self):
        lv=[100.0];tv=[1.0]
        for i in range(40):
            lv.append(lv[-1]*(0.995 if i%2==0 else 1.004));tv.append(tv[-1]+1)
        st=states(lv,tv);self.assertFalse(st[-1]["M4"])
    def test_follow_through_and_exit(self):
        lv=[100,95,90,91,92,93,95.0];tv=[1,1,1,1,1,1,2.0]   # low at index 2, day 4 after low (+2.2%, higher volume)
        st=states(lv,tv);self.assertFalse(st[5]["M5"]);self.assertTrue(st[6]["M5"])
        st=states(lv+[89.0],tv+[1.0]);self.assertFalse(st[-1]["M5"])   # below the rally low ends the uptrend
    def test_ftd_needs_volume(self):
        st=states([100,95,90,91,92,93,95.0],[1,1,1,1,1,1,0.5]);self.assertFalse(st[6]["M5"])

class TestEvaluate(unittest.TestCase):
    def test_works_when_taken_better(self):
        tr=[]
        for y in range(2020,2027):
            w="A" if y<2022 else "B"
            tr+=[dict(net=.03,year=y,window=w,allow={r:True for r in RULES}) for _ in range(10)]
            tr+=[dict(net=-.02,year=y,window=w,allow={r:False for r in RULES}) for _ in range(10)]
        ev=evaluate(tr)
        self.assertTrue(ev["M1"]["a"]["ok"]);self.assertTrue(ev["M1"]["c_both_windows"]);self.assertEqual(ev["M1"]["a"]["years_better"],7)
    def test_few_years_not_ok(self):
        tr=[dict(net=.03,year=2020,window="A",allow={r:True for r in RULES})]*10+[dict(net=-.02,year=2020,window="A",allow={r:False for r in RULES})]*10
        self.assertFalse(evaluate(tr)["M1"]["a"]["ok"])
if __name__=="__main__":unittest.main()
