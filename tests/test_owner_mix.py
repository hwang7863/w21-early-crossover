import unittest,random
from research import exploratory_owner_mix as m
from research import exploratory_known_algos as ka
def row(**kw):
    r=dict(close=120,ma10=110,ma30=100,ma40=95,ma40_4=93,lo52=80,hi52=130,rs=75,high6=115,rebreak_volume=2.5,pop=.8,pullback=.3,
           w21=True,earn=1.0,leader=.5,peers8=.01,weeks_since_peak=4)
    r.update(kw);return r
class T(unittest.TestCase):
    def test_base_equals_tt_bo(self):
        rng=random.Random(1)
        for _ in range(500):
            r=row(close=rng.uniform(80,140),rs=rng.uniform(0,100),rebreak_volume=rng.uniform(0,4),high6=rng.uniform(90,140))
            self.assertEqual(m.matches(r,()),ka.match("TT_BO",r))
    def test_pieces(self):
        self.assertTrue(m.matches(row(),("EARN","W21","GIVEBACK")))
        self.assertFalse(m.matches(row(),("LEADER",)))
        self.assertFalse(m.matches(row(rs=10),()));self.assertTrue(m.matches(row(rs=10),("noRS",)))
        self.assertFalse(m.matches(row(pop=.8,pullback=.1),("GIVEBACK",)))  # gave back 22.5% of the rise
if __name__=="__main__":unittest.main()
