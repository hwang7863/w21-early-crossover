import unittest
from datetime import date,timedelta
from research import exploratory_owner_earn as e

def bars(closes,turn):
    d=date(2024,1,5);return [dict(week=d+timedelta(days=7*k),high=c*1.01,low=c*.99,close=c,turnover=t) for k,(c,t) in enumerate(zip(closes,turn))]

class T(unittest.TestCase):
    def base(self):
        c=[100]*10+[100-5*k for k in range(1,11)]+[50]*14+[49,48,49,50,50.5]
        t=[5]*(len(c)-2)+[20,6]
        return c,t
    def test_bottom_ready_volume(self):
        c,t=self.base();b=bars(c,t);self.assertTrue(e.technical(b,len(b)-1))
    def test_no_volume(self):
        c,t=self.base();t=[5]*len(t);b=bars(c,t);self.assertFalse(e.technical(b,len(b)-1))
    def test_large_needs_less(self):
        c,t=self.base();t=t[:-2]+[9,6];b=bars(c,t)
        self.assertFalse(e.technical(b,len(b)-1))
        self.assertTrue(e.technical(b,len(b)-1,{str(b[-2]["week"])}))
    def test_earnings(self):
        self.assertTrue(e.improving(dict(operating_growth_yoy=.1)))
        self.assertTrue(e.improving(dict(operating_growth_yoy=None,turnaround_yoy=True)))
        self.assertFalse(e.improving(dict(operating_growth_yoy=-.1,turnaround_yoy=False,turnaround_qoq=False)))
        self.assertFalse(e.improving(None))
if __name__=="__main__":unittest.main()

class Cross(unittest.TestCase):
    def test_cross_week(self):
        c=[100]*40+[100-5*k for k in range(1,11)]+[50]*14+[49,48,49,50,56]
        t=[5]*(len(c)-2)+[20,6];b=bars(c,t);i=len(b)-1
        self.assertTrue(e.technical(b,i,mode="cross"))
        self.assertFalse(e.technical(b,i-1,mode="cross"))

class Lookup(unittest.TestCase):
    def test_bare_code_and_date(self):
        seen=[]
        def look(code,asof):seen.append((code,asof));return dict(operating_growth_yoy=.2)
        self.assertTrue(e.earn_of(look,"KOSPI:009150","2026-12-11"))
        self.assertEqual(seen,[("009150","20261211")])
