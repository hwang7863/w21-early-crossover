import unittest
from datetime import date,timedelta
from research.exploratory_scaling import scaled
from research.exploratory_breakout import COST

def series(rows):
    d0=date(2024,1,1)
    return [dict(date=d0+timedelta(days=i),open=o,high=h,low=l,close=c) for i,(o,h,l,c) in enumerate(rows)]

class TestScaling(unittest.TestCase):
    def setUp(self):
        self.s=series([(100,101,99,100),(100,106,99,105),(105,121,104,120)])
        self.o=dict(net=1.2*(1-COST)-1,sessions=2)   # target hit on session 2 at 120
    def test_full(self):
        self.assertAlmostEqual(scaled(self.s,0,self.o,"full"),self.o["net"])
    def test_pyramid_adds_at_plus5(self):
        n=scaled(self.s,0,self.o,"pyramid")
        self.assertAlmostEqual(n,.5*(1.2*(1-COST)-1)+.5*(120/105*(1-COST)-1))
    def test_average_never_triggered_leaves_cash(self):
        self.assertAlmostEqual(scaled(self.s,0,self.o,"average"),.5*(1.2*(1-COST)-1))
    def test_average_gap_fill_at_open(self):
        s=series([(100,101,99,100),(93,95,92,94),(94,95,90,91)])
        o=dict(net=.91*(1-COST)-1,sessions=2)
        self.assertAlmostEqual(scaled(s,0,o,"average"),.5*(.91*(1-COST)-1)+.5*(91/93*(1-COST)-1))
if __name__=="__main__":unittest.main()
