import unittest
from research.exploratory_robust import bootstrap,summary

class TestRobust(unittest.TestCase):
    def ev(self,m,net):return dict(code="A",entry_date=f"2024-{m:02d}-03",net=net)
    def test_bootstrap_bounds(self):
        ev=[self.ev(m,.2 if m%2 else -.1) for m in range(1,13)]
        b=bootstrap(ev,reps=500)
        self.assertLessEqual(b["mean_low"],b["mean_high"]);self.assertTrue(0<=b["hit_low"]<=b["hit_high"]<=1)
    def test_summary_years(self):
        s=summary([self.ev(1,.2),self.ev(2,-.1)])
        self.assertEqual(s["n"],2);self.assertAlmostEqual(s["hit"],.5);self.assertIn("2024",s["years"])
    def test_empty(self):self.assertEqual(summary([])["n"],0)
if __name__=="__main__":unittest.main()
