import unittest
from datetime import date,timedelta
from research import exploratory_gc_combo as g
def bars(c,t=None):
    d=date(2024,1,5);t=t or [1e9]*len(c);return [dict(week=d+timedelta(days=7*k),high=x,low=x,close=x,turnover=v) for k,(x,v) in enumerate(zip(c,t))]
class T(unittest.TestCase):
    def test_combos(self):self.assertEqual(len(g.COMBOS),8);self.assertIn("GEVT",g.COMBOS)
    def test_golden_week_only(self):
        c=[100]*10+[100-3*k for k in range(1,11)]+[70]*4+[75,82,90,100,110,120];b=bars(c)
        hits=[i for i in range(21,len(b)) if g.golden(b,i)];self.assertEqual(len(hits),1)
    def test_volume(self):
        b=bars([10]*10,[1]*9+[5]);self.assertTrue(g.volume(b,9,set()))
        b=bars([10]*10,[1]*9+[2]);self.assertFalse(g.volume(b,9,set()));self.assertTrue(g.volume(b,9,{str(b[9]["week"])}))
if __name__=="__main__":unittest.main()
