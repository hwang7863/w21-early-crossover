import unittest
from research import exploratory_combined as c

class T(unittest.TestCase):
    def test_gave_back(self):
        # base 100, peak 200 (pop 1.0), settle 150 -> pullback 0.25, gave back half the rise
        self.assertAlmostEqual(c.gave_back(dict(pop=1.0,pullback=.25)),.5)
    def test_tags(self):
        r=dict(pop=.5,pullback=.2,volatility=.02,slope_20w=0.0)
        t=c.tags(r,True);self.assertTrue(t["owner2"] and t["calm"] and t["green"])
        self.assertFalse(c.tags(dict(r,pop=.3),True)["owner2"])
        self.assertFalse(c.tags(dict(r,volatility=.05),True)["calm"])
