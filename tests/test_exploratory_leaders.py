import unittest
from datetime import date,timedelta
from research import exploratory_leaders as el

class TestAttention(unittest.TestCase):
    def test_top_turnover_and_window(self):
        d0=date(2024,1,1);cal=[d0+timedelta(days=i) for i in range(40)]
        rows=[dict(code=f"KOSDAQ:{k}",date=d,turnover=float(k)) for d in cal for k in range(40)]
        rows.append(dict(code="KOSDAQ:5",date=cal[3],turnover=1e9))
        days=el.attention_days(rows,top=3)
        self.assertEqual(days["KOSDAQ:5"],[cal[3]])
        self.assertTrue(el.recently_attended(days["KOSDAQ:5"],cal,cal[20]))
        self.assertFalse(el.recently_attended(days["KOSDAQ:5"],cal,cal[30]))
        self.assertIsNone(el.recently_attended(days["KOSDAQ:5"],cal,cal[5]))
        self.assertFalse(el.recently_attended(days["KOSDAQ:5"],cal,cal[2]) or False)

class TestVolumeRebound(unittest.TestCase):
    def bars(self,last):
        w=date(2024,1,5);out=[dict(week=w+timedelta(weeks=i),close=100.0,turnover=10.0) for i in range(30)]
        out[-1:]=[]
        out.append(dict(week=w+timedelta(weeks=29),**last))
        return out
    def test_surge_week_detected(self):
        b=self.bars(dict(close=112.0,turnover=25.0))
        self.assertTrue(el.volume_rebound(b,b[-1]["week"]))
    def test_rise_without_turnover_rejected(self):
        b=self.bars(dict(close=112.0,turnover=15.0))
        self.assertFalse(el.volume_rebound(b,b[-1]["week"]))
    def test_future_week_not_used(self):
        b=self.bars(dict(close=112.0,turnover=25.0))
        self.assertFalse(el.volume_rebound(b,b[-5]["week"]))
if __name__=="__main__":unittest.main()
