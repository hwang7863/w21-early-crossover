import unittest
from datetime import date,timedelta
from research import exploratory_reignite_long as r

def wk(prices,vols):
    d=date(2024,1,5);out=[]
    for p,v in zip(prices,vols):
        out.append(dict(week=d,open=p,high=p*1.02,low=p*.98,close=p,turnover=v));d+=timedelta(days=7)
    return out

class T(unittest.TestCase):
    def shape(self,last_close=60,settle=33):
        p=[12]*30+[12+i*8 for i in range(21)]+[180-i*5 for i in range(30)]+[settle]*4+[last_close]   # rise 15x, long quiet, breakout
        v=[1]*(len(p)-1)+[10]
        return wk(p,v)
    def test_kpi_like_shape_found(self):
        b=self.shape();sig=r.reignite(b)
        self.assertEqual([i for i,_,_ in sig],[len(b)-1])
        info=sig[0][2];self.assertGreater(info["rise"],10);self.assertTrue(.5<=info["gave_back"]<1)
    def test_full_giveback_rejected(self):
        self.assertEqual(r.reignite(self.shape(last_close=12,settle=10)),[])
