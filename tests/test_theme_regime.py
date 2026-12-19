import unittest
from research import theme_regime as t
class T(unittest.TestCase):
    def test_index_equal_weight(self):
        ix=t.index([[10,11,11],[10,9,9]]);self.assertAlmostEqual(ix[1],100.0);self.assertAlmostEqual(ix[2],100.0)
    def test_stage(self):
        self.assertEqual(t.stage(0,.05,.1,True),"뜨는 중");self.assertEqual(t.stage(0,.05,-.1,False),"반등 중")
        self.assertEqual(t.stage(0,-.05,.1,True),"식는 중");self.assertEqual(t.stage(0,-.05,-.1,False),"내려가는 중")
    def test_baskets_merge(self):
        b=t.baskets();self.assertIn("정보보안",b);self.assertNotIn("정보보안 / 양자암호",b);self.assertIn("반도체 대장",b)
if __name__=="__main__":unittest.main()
