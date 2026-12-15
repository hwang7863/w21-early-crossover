import unittest
from datetime import date,timedelta
from research.exploratory_portfolio_split import portfolio,summarize

def t(i,sessions,net,closes,surge=1):
    return dict(code=str(i),market="K",surge=surge,i=i,exit_i=i+sessions,net=net,entry=closes[0],closes=closes)

class TestPortfolio(unittest.TestCase):
    def test_single_slot_compounds(self):
        a=t(0,2,.1,[100,105,110]);b=t(3,1,-.05,[50,47.5])
        eq=portfolio([a,b],5,1)
        self.assertAlmostEqual(eq[2],1.1);self.assertAlmostEqual(eq[4],1.1*.95)
    def test_slot_freed_next_session(self):
        a=t(0,2,.1,[100,105,110]);b=t(2,1,.2,[10,12])
        eq=portfolio([a,b],4,1);self.assertAlmostEqual(eq[-1],1.1)   # b starts on a's exit day: no slot
    def test_two_slots_split(self):
        a=t(0,1,.1,[100,110]);b=t(0,1,-.1,[100,90],surge=0)
        eq=portfolio([a,b],2,2);self.assertAlmostEqual(eq[1],1.0)
        self.assertAlmostEqual(eq[0],1.0)
    def test_mark_to_market(self):
        a=t(0,2,.2,[100,80,120])
        eq=portfolio([a],3,1);self.assertAlmostEqual(eq[1],.8)
    def test_summary_drawdown_and_years(self):
        days=[date(2024,1,1)+timedelta(days=i) for i in range(4)]
        s=summarize([1.0,1.2,0.9,1.0],days);self.assertAlmostEqual(s["max_drawdown"],.25);self.assertIsNone(s["one_year_success"])
if __name__=="__main__":unittest.main()
