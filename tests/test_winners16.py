import unittest
from research import exploratory_winners16 as w
class T(unittest.TestCase):
    def test_tags(self):
        t=w.tags(dict(rebreak_volume=2.4,pop=.86),"leader");self.assertTrue(all(t.values()))
        t=w.tags(dict(rebreak_volume=1.9,pop=.86),"middle");self.assertEqual((t["V2"],t["P60"],t["L"]),(False,True,False))
    def test_keep(self):
        t=dict(V2=True,P60=True,L=False)
        self.assertTrue(w.keep("V2_P60",t));self.assertFalse(w.keep("V2_P60_L",t));self.assertTrue(w.keep("all",t))
if __name__=="__main__":unittest.main()
