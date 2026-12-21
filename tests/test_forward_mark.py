import unittest
from research import forward_mark as f
class T(unittest.TestCase):
    def test_mark(self):
        r=f.mark(100,[dict(high=110,close=105),dict(high=121,close=119)]);self.assertTrue(r[1]);self.assertAlmostEqual(r[0],.195)
        r=f.mark(100,[dict(high=110,close=90)]);self.assertFalse(r[1]);self.assertAlmostEqual(r[0],-.105)
        self.assertIsNone(f.mark(100,[]))
    def test_summary(self):
        s=f.summarize([dict(name="a",result=.1,hit20=False),dict(name="b",result=-.2,hit20=False)])
        self.assertEqual((s["n"],s["win_rate"],s["worst"]),(2,50.0,"b"))
if __name__=="__main__":unittest.main()
