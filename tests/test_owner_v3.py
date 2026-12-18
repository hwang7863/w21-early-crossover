import unittest
from datetime import date,timedelta
from research import exploratory_owner_v3 as o

def bars(closes,turn):
    d=date(2024,1,5);return [dict(week=d+timedelta(days=7*k),high=c*1.02,low=c*.98,close=c,turnover=t) for k,(c,t) in enumerate(zip(closes,turn))]

class T(unittest.TestCase):
    def shape(self,settle=60,last=80,vol=10,dip=(90,80,70)):
        c=[50]*30+[50,60,70,80,90,100]+list(dip)+[settle]*15+[last]
        t=[5]*30+[20]*6+[8]*3+[2]*15+[vol]
        return bars(c,t)
    def test_owner_shape_fires_A(self):
        b=self.shape();i=len(b)-1
        self.assertTrue(o.breakout(b,i));self.assertIsNotNone(o.setup(b,i))
        self.assertIn("A",o.tags(b)[str(b[i]["week"])])
    def test_shallow_settle_is_not_enough(self):
        b=self.shape(settle=85,last=95,dip=(95,90,88));self.assertIsNone(o.setup(b,len(b)-1))
    def test_deeper_than_start_still_counts(self):
        b=self.shape(settle=40,last=50);self.assertIsNotNone(o.setup(b,len(b)-1))
    def test_no_volume_no_breakout(self):
        b=self.shape(vol=4);self.assertFalse(o.breakout(b,len(b)-1))
    def test_loud_base_is_not_quiet(self):
        b=self.shape()
        for x in b[-5:-1]:x["turnover"]=50
        self.assertIsNone(o.setup(b,len(b)-1))
if __name__=="__main__":unittest.main()
