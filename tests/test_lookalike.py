import unittest
from datetime import date,timedelta
import numpy as np
from research import exploratory_lookalike as k

class T(unittest.TestCase):
    def test_identical_shape_scores_one(self):
        c=[10+i+(i%3) for i in range(70)];t=[1e9*(1+i%4) for i in range(70)]
        tpl=dict(close=c[-65:],turnover=[x/1e9 for x in t[-65:]],code="X")
        d=date(2024,1,5);b=[dict(week=d+timedelta(days=7*i),close=c[i],turnover=t[i]) for i in range(70)]
        s=k.similarity_table({"A:000010":b},tpl)
        self.assertAlmostEqual(s[("A:000010",str(b[-1]["week"]))],1.0,places=6)
        self.assertEqual(len(s),6)
    def test_gap_excluded(self):
        c=[10+i for i in range(66)];tpl=dict(close=c[:65],turnover=[1]*65,code="X")
        d=date(2024,1,5);b=[dict(week=d+timedelta(days=7*i+(7 if i>30 else 0)),close=c[i],turnover=1e9) for i in range(66)]
        self.assertEqual(k.similarity_table({"A":b},tpl),{})
