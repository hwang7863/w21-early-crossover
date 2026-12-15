import unittest
from datetime import date,timedelta
from research.exploratory_first_rise import first_rise,tercile_cuts

def bars(closes):
    d=date(2020,1,3)
    return [dict(week=d+timedelta(days=7*i),open=c,high=c*1.02,low=c*.98,close=c,turnover=1) for i,c in enumerate(closes)]

class T(unittest.TestCase):
    def test_fires_after_first_rise_and_settle(self):
        cl=[100]*14+[100,110,125,140,148,150,144,140,138,137,136,136,137,140,146,152,158,164]
        out=first_rise(bars(cl))
        self.assertTrue(out and out[0][1]=="first_rise_settle")
    def test_no_fire_when_rise_too_big(self):
        cl=[100]*14+[100,140,200,260,300,300,280,262,258,256,256,256,258,266,280,292,304,316]
        self.assertEqual(first_rise(bars(cl)),[])
    def test_no_fire_when_settle_gives_back_more_than_half(self):
        cl=[100]*14+[100,110,125,140,148,150,130,115,112,112,112,112,113,117,123,128,133,138]
        self.assertEqual(first_rise(bars(cl)),[])
    def test_terciles(self):
        self.assertEqual(tercile_cuts(list(range(9))),(3,6))
