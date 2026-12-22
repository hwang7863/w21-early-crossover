import unittest
from research import exploratory_known_algos as k
def row(**kw):
    r=dict(close=120,ma10=110,ma30=100,ma40=95,ma40_4=93,ma30_4=98,ma30_prev=99,prev_close=98,lo52=80,hi52=130,rs=75,
           high6=115,rebreak_volume=2.5,pop=.8,volatility=.06,rest_depth=.2,r26=.3,week="w",net=.1,excess=.05,entry="2024-01-02")
    r.update(kw);return r
class T(unittest.TestCase):
    def test_rules(self):
        r=row();self.assertTrue(k.match("TT",r));self.assertTrue(k.match("TT_BO",r));self.assertTrue(k.match("WIN26",r))
        self.assertFalse(k.match("TT",row(close=90)));self.assertFalse(k.match("QM",r))  # rs 75 < 80
        self.assertTrue(k.match("QM",row(rs=85)));self.assertTrue(k.match("ST2",row(close=101,ma30=100)))
        self.assertFalse(k.match("ST2",row(prev_close=101)))
    def test_rs(self):
        rs=[row(r26=x) for x in (.1,.3,.2)];k.add_rs(rs);self.assertEqual([r["rs"] for r in rs],[0,100,50])
if __name__=="__main__":unittest.main()
