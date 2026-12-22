import unittest
from datetime import date,timedelta
from research import exploratory_hw_cross as h
def bars(closes):
    d0=date(2020,1,3)
    return [dict(week=d0+timedelta(days=7*k),open=c,high=c*1.01,low=c*.99,close=c,turnover=1e10) for k,c in enumerate(closes)]
class T(unittest.TestCase):
    def test_cross_week_only(self):
        c=[100]*100+[100-k for k in range(25)]+[75+6*k for k in range(15)]
        b=bars(c);flags=[]
        for i in range(124,len(b)):
            f=h.week_features(b,i)
            if f is not None:flags.append(f["xa"])
        self.assertEqual(sum(flags),1)  # only the crossing week, not the weeks after
    def test_short_history(self):
        b=bars([100]*80);f=h.week_features(b,79)
        if f:self.assertIsNone(f["xa"]);self.assertFalse(h.match("XA",f))
if __name__=="__main__":unittest.main()
