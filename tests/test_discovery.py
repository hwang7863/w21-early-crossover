import unittest,random
from research import exploratory_discovery as d

class T(unittest.TestCase):
    def test_discover_finds_planted_rule(self):
        rng=random.Random(1);rows=[]
        for i in range(3000):
            r={f:rng.random() for f in d.FEATURES};r["week"]=f"w{i%100}"
            r["excess"]=(0.05 if r["pop"]<0.4 and r["dryup"]<0.4 else 0)+rng.gauss(0,0.05);r["net"]=r["excess"];r["entry"]="2021-01-01"
            rows.append(r)
        cuts,chosen,n=d.discover(rows)
        self.assertEqual({f for f,_ in chosen[0]["rule"]},{"pop","dryup"})
        e=d.evaluate(rows,chosen[0]["rule"],cuts);self.assertGreater(e["mean_excess"],0.02);self.assertLess(e["p_block"],0.01)
    def test_quintiles(self):
        c=d.quintile_cuts(list(range(10)));self.assertEqual(c,[2,4,6,8]);self.assertEqual(d.q_of(5,c),2)
