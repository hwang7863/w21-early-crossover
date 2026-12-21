import unittest
from datetime import date,timedelta
from research.exploratory_daytrade import short
def mk(bars):
    d0=date(2024,1,1);cal=[d0+timedelta(days=i) for i in range(len(bars))]
    return [dict(date=d,open=o,high=h,low=l,close=c) for d,(o,h,l,c) in zip(cal,bars)],{d:i for i,d in enumerate(cal)}
class T(unittest.TestCase):
    def test_day_and_close_bet(self):
        s,pos=mk([(90,96,90,95),(100,104,99,102),(103,105,101,104)]+[(104,104,104,104)]*12)
        self.assertAlmostEqual(short(s,1,pos,"day_open_close")["net"],102/100*.995-1)
        self.assertAlmostEqual(short(s,1,pos,"close_bet_sig")["net"],100/95*.995-1)
        self.assertAlmostEqual(short(s,1,pos,"close_bet_next")["net"],103/102*.995-1)
        self.assertAlmostEqual(short(s,1,pos,"hold1")["net"],104/100*.995-1)
    def test_targets(self):
        s,pos=mk([(100,100,100,100),(100,107,99,106)]+[(106,106,106,106)]*12)
        self.assertEqual(short(s,1,pos,"t5_h5")["reason"],"target")
        s,pos=mk([(100,100,100,100),(100,101,94,95)]+[(95,95,95,95)]*12)
        r=short(s,1,pos,"t10_h10");self.assertEqual(r["reason"],"stop");self.assertAlmostEqual(r["net"],.95*.995-1)
if __name__=="__main__":unittest.main()
