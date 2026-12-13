import unittest
from datetime import date,timedelta
from research.exploratory_halfway import halfway,summarize

def series(rows):
    d0=date(2024,1,1)
    return [dict(date=d0+timedelta(days=i),open=100,high=h,low=l,close=c,turnover=t) for i,(h,l,c,t) in enumerate(rows)]

class TestHalfway(unittest.TestCase):
    def test_reach_after_15(self):
        s=series([(101,99,100,10)]*2+[(117,105,116,30)]+[(118,110,115,10)]*3+[(121,112,119,10)]+[(110,108,109,10)]*30)
        h=halfway(s,0)
        self.assertEqual(h["sessions_to_15"],2);self.assertTrue(h["reach20_first"]);self.assertEqual(h["hold"],.2)
        self.assertTrue(h["signals"]["fast"]);self.assertTrue(h["signals"]["volume_surge"]);self.assertTrue(h["signals"]["big_day"])
    def test_giveback_then_reach(self):
        s=series([(101,99,100,10),(116,105,115,10),(110,104,106,10),(121,110,119,10)]+[(110,108,109,10)]*30)
        h=halfway(s,0);self.assertTrue(h["reach20"]);self.assertTrue(h["giveback_first"]);self.assertFalse(h["reach20_first"])
    def test_never_reaches(self):
        s=series([(101,99,100,10),(116,105,115,10)]+[(112,104,106,10)]*30)
        h=halfway(s,0);self.assertFalse(h["reach20"]);self.assertAlmostEqual(h["hold"],.06);self.assertAlmostEqual(h["sell_now"],.15)
    def test_target_before_mark_excluded(self):
        s=series([(101,99,100,10),(121,105,114,10)]+[(110,104,106,10)]*30)
        self.assertIsNone(halfway(s,0))
    def test_incomplete_window(self):
        self.assertIsNone(halfway(series([(116,105,115,10)]*5),0))
    def test_summary(self):
        r=summarize([dict(reach20=True,reach20_first=True,giveback_first=False,sell_now=.15,hold=.2),
                     dict(reach20=False,reach20_first=False,giveback_first=True,sell_now=.16,hold=-.05)])
        self.assertEqual(r["n"],2);self.assertAlmostEqual(r["hold_mean"],.075);self.assertAlmostEqual(r["reach20"],.5)
if __name__=="__main__":unittest.main()
