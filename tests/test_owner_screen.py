import unittest
from datetime import date,timedelta
from research import owner_screen as os_

class TestCheck(unittest.TestCase):
    def test_cross_detected_with_flags(self):
        w0=date(2024,1,5)
        closes=[100-i*2.5 for i in range(24)]+[42,44,47,50,54,58,63,70]
        bars=[dict(week=w0+timedelta(weeks=i),open=c,high=c*1.02,low=c*0.98,close=c,turnover=10.0*(3 if i==len(closes)-3 else 1)) for i,c in enumerate(closes)]
        cal=[w0+timedelta(days=i) for i in range(0,7*len(closes)) if (w0+timedelta(days=i)).weekday()<5]
        info=lambda code,w:dict(kind="leader",emerging_laggard=False,early_revival=False)
        r=os_.check("KOSDAQ:000001",bars,info,{"KOSDAQ:000001":[cal[-3]]},cal,{},{"KOSDAQ:000001":"A"})
        self.assertTrue(r["latest_cross"])
        self.assertEqual(r["weeks"][-1]["sector_kind"],"leader")
        self.assertIn("meets_all_latest_week",r)
    def test_short_history(self):
        r=os_.check("KOSDAQ:1",[],None,{},[],{},{})
        self.assertEqual(r["status"],"insufficient_history")
if __name__=="__main__":unittest.main()
