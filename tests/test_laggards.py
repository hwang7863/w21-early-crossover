import unittest
from datetime import date,timedelta
from research.laggards import classify
class TestLaggards(unittest.TestCase):
    def test_ranks_and_future(self):
        w=date(2026,6,5)
        rows=[dict(week=w-timedelta(weeks=i),code=str(j),sector="S",ret=(j-2)*.02 if i else (.1 if j==0 else .01)) for i in range(4) for j in range(5)]
        got={x["code"]:x for x in classify(rows,w)}
        self.assertEqual(got["0"]["kind"],"laggard")
        self.assertTrue(got["0"]["emerging_laggard"])
        self.assertEqual(got["4"]["kind"],"leader")
        self.assertAlmostEqual(got["0"]["current_excess"],.09)
        rows.append(dict(week=w+timedelta(weeks=1),code="0",sector="S",ret=9))
        self.assertEqual(got,{x["code"]:x for x in classify(rows,w)})
    def test_ties(self):
        w=date(2026,6,5)
        rows=[dict(week=w-timedelta(weeks=i),code=str(j),sector="S",ret=.01) for i in range(4) for j in range(5)]
        self.assertTrue(all(x["prior_rank"]==.5 and x["kind"]=="middle" for x in classify(rows,w)))
    def test_missing(self):
        w=date(2026,6,5)
        rows=[dict(week=w-timedelta(weeks=i),code=str(j),sector="S",ret=.01) for i in range(4) for j in range(5)]
        self.assertEqual(classify(rows[1:],w),[])
if __name__=="__main__":unittest.main()
