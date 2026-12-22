import unittest
from research import exploratory_hw520_downside as d
class T(unittest.TestCase):
    def test_path(self):
        s=[dict(low=95,high=101),dict(low=85,high=96),dict(low=80,high=90),dict(low=88,high=125)]+[dict(low=100,high=100)]*40
        p=d.path_stats(s,0,100,dict(sessions=2,reason="weekly_stop"))
        self.assertAlmostEqual(p["mae"],-.20);self.assertTrue(p["came_back20"])
        p=d.path_stats(s,0,100,dict(sessions=1,reason="target"));self.assertIsNone(p["came_back20"]);self.assertAlmostEqual(p["mae"],-.15)
    def test_describe(self):
        rows=[dict(net=n,mae=m,reason=r,came_back20=c,entry="2023-01-02",name="x") for n,m,r,c in
              [(.2,-.05,"target",None),(-.12,-.15,"weekly_stop",False),(-.3,-.35,"weekly_stop",True),(.02,-.03,"time",None)]]
        x=d.describe(rows);self.assertEqual(x["n"],4);self.assertAlmostEqual(x["stop_rate"],.5);self.assertAlmostEqual(x["stop_came_back20"],.5)
        self.assertAlmostEqual(x["worst"],-.3);self.assertAlmostEqual(x["share_net_le_minus25"],.25)
if __name__=="__main__":unittest.main()
