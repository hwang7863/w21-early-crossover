import unittest
from datetime import date,timedelta
from research.exploratory_fair import common_share,features,deciles,trend_ok,block_p

class TestFair(unittest.TestCase):
    def test_common_share(self):
        self.assertTrue(common_share("KOSPI:005930","삼성전자"))
        self.assertFalse(common_share("KOSPI:005935","삼성전자우"))
        self.assertFalse(common_share("KOSDAQ:123450","하나스팩10호"))
    def test_features(self):
        s=[dict(close=100*(1.01 if i%2 else 1),turnover=4e9) for i in range(70)]
        f=features(s,65);self.assertGreater(f["vol"],0);self.assertEqual(f["turn"],4e9)
        self.assertIsNone(features(s,30))
    def test_deciles(self):
        d=deciles(list(range(100)));self.assertEqual(d(0),0);self.assertEqual(d(99),9);self.assertEqual(d(55),5)
    def test_trend_ok(self):
        up=[dict(close=100+i) for i in range(80)];down=[dict(close=200-i) for i in range(80)]
        self.assertTrue(trend_ok(up,75));self.assertFalse(trend_ok(down,75));self.assertFalse(trend_ok(up,60))
    def test_block_p(self):
        diff,p=block_p({"w1":[.02,.03],"w2":[.01],"w3":[.02]},boot=500);self.assertGreater(diff,0);self.assertLess(p,.05)
        diff,p=block_p({"w1":[.05],"w2":[-.05]},boot=500);self.assertGreater(p,.2)
if __name__=="__main__":unittest.main()
