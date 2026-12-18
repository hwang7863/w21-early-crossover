import unittest
from datetime import date,timedelta
from research import exploratory_owner_large as L
from research import exploratory_owner_v3 as v3

def bars(closes,turn):
    d=date(2024,1,5);return [dict(week=d+timedelta(days=7*k),high=c*1.02,low=c*.98,close=c,turnover=t) for k,(c,t) in enumerate(zip(closes,turn))]

class T(unittest.TestCase):
    def test_large_set_keeps_top(self):
        old=L.TOP;L.TOP=1
        try:
            s=L.large_set({"A":bars([10]*30,[5]*30),"B":bars([10]*30,[9]*30)})
            self.assertEqual(s[str(bars([10]*30,[1]*30)[-1]["week"])],{"B"})
        finally:L.TOP=old
    def test_lower_volume_bar_for_large(self):
        c=[50]*30+[50,60,70,80,90,100]+[90,80,70]+[60]*15+[80]
        t=[5]*30+[20]*6+[8]*3+[2]*15+[4]
        b=bars(c,t);w=str(b[-1]["week"])
        self.assertNotIn("A",v3.tags(b).get(w,set()))
        self.assertIn("A",v3.tags(b,1.5)[w])
if __name__=="__main__":unittest.main()
