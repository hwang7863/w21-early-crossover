import unittest,random
from research import exploratory_rotation as m
class T(unittest.TestCase):
    def rows(self):return [("a","2023-01-02",{.2:(.2,"2023-01-10",5)}),("b","2023-01-09",{.2:(-.5,"2023-01-20",5)}),("c","2023-01-16",{.2:(-.1,"2023-01-25",5)})]
    def test_one_slot_skips_while_holding(self):
        x=m.summarize(self.rows(),.2,1,1,runs=20);self.assertAlmostEqual(x["median"],1.2*.9);self.assertEqual(x["trades_per_year"],2);self.assertAlmostEqual(x["drawdown_median"],.1);self.assertEqual(x["losing_run_median"],1)
    def test_two_slots(self):
        x=m.summarize(self.rows(),.2,2,1,runs=20)   # +.1 of 1.0, then b loses 25% of start, c uses half of 1.1
        self.assertAlmostEqual(x["median"],1+.1-.25-.055);self.assertEqual(x["trades_per_year"],3)
if __name__=="__main__":unittest.main()
