import unittest
from research import theme_cycle as t
class T(unittest.TestCase):
    def test_waves_and_describe(self):
        idx=[100]*10+[100,103,106,110,112]+[112]*20+[112,116,120,124]+[124]*5
        r=t.waves(idx);self.assertEqual(len(r),2)
        d=t.describe(idx,r);self.assertEqual(d["waves"],2);self.assertGreater(d["median_gap_sessions"],2);self.assertEqual(d["revisit_20"],0);self.assertEqual(d["median_gap_sessions"],22)
if __name__=="__main__":unittest.main()
