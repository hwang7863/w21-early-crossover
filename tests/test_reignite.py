import unittest
from datetime import date,timedelta
from research.exploratory_reignite import check,reignite

def bars(rows):
    d=date(2020,1,3)
    return [dict(week=d+timedelta(days=7*i),high=h,low=l,close=c,turnover=t) for i,(h,l,c,t) in enumerate(rows)]

class T(unittest.TestCase):
    def setUp(self):
        r=[(105,95,100,10)]*16+[(102,90,95,10)]                       # base 90 at week 16
        r+=[(120,100,118,30),(150,118,145,40),(160,140,150,30)]       # first rise to 160
        r+=[(150,120,125,10),(130,110,115,8),(120,105,110,6),(115,104,108,5),(112,103,105,5),(110,102,104,5)]
        r+=[(110,101,103,5),(108,100,102,5),(106,99,100,5)]           # settle to 99 (gave back ~87%)
        r+=[(130,101,128,40)]                                         # re-ignition week
        self.b=bars(r)
    def test_fires_on_reignition(self):
        i=len(self.b)-1;f=check(self.b,i)
        self.assertIsNotNone(f);self.assertGreater(f["volume_x"],3);self.assertLess(f["vs_peak"],0)
        self.assertEqual(reignite(self.b)[-1][0],i)
    def test_needs_volume(self):
        self.b[-1]["turnover"]=12;self.assertIsNone(check(self.b,len(self.b)-1))
    def test_not_after_big_run_above_peak(self):
        self.b[-1].update(close=200,high=205);self.assertIsNone(check(self.b,len(self.b)-1))
