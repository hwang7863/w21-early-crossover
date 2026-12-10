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


class TestExtendedRevival(unittest.TestCase):
    def test_older_leader_and_no_future_use(self):
        from datetime import date, timedelta
        from research.revival import extended_revival_features, revival_features
        w = date(2025, 6, 6)
        h = {(w - timedelta(weeks=i), "S"): dict(leading=(i == 8), rs3=.1 if i == 0 else .01) for i in range(13)}
        x = extended_revival_features(w, "S", h)
        self.assertTrue(x["older_former_leader"])
        self.assertTrue(x["older_early_revival"])
        self.assertTrue(x["any_former_early_revival"])
        self.assertFalse(revival_features(w, "S", h)["former_leader"])  # original definition unchanged
        h[w + timedelta(weeks=1), "S"] = dict(leading=True, rs3=9)
        self.assertEqual(extended_revival_features(w, "S", h), x)
        del h[w - timedelta(weeks=1), "S"]
        self.assertIsNone(extended_revival_features(w, "S", h))
