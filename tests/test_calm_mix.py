import unittest
from research import exploratory_calm_mix as m
class T(unittest.TestCase):
    def test_cohorts(self):
        self.assertEqual(m.COHORTS[0],"C");self.assertIn("CE",m.COHORTS);self.assertTrue(all(c.startswith("C") for c in m.COHORTS))
if __name__=="__main__":unittest.main()
