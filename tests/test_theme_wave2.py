import unittest
from research import exploratory_theme_wave2 as t
class T(unittest.TestCase):
    def test_wave(self):
        idx=[1,1,1,1,1,1.0,1.2,1.1,1.05,1.0,1.08]   # rise to week 6, dip 3 weeks, up again
        self.assertTrue(t.wave(idx))
    def test_no_second_wave(self):
        self.assertFalse(t.wave([1,1,1,1,1,1.0,1.2,1.1,1.05,1.0,1.01]))
    def test_no_first_wave(self):
        self.assertFalse(t.wave([1,1,1,1,1,1.0,1.05,1.0,0.98,0.95,1.0]))
    def test_group_index(self):
        weeks=list(range(12));close={"a":{w:10+w for w in weeks},**{f"p{k}":{w:10.0 for w in weeks} for k in range(5)}}
        ix=t.group_index(["a"]+[f"p{k}" for k in range(5)],weeks,close,11)
        self.assertEqual(len(ix),11);self.assertGreater(ix[-1],1)
if __name__=="__main__":unittest.main()
