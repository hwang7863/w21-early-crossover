import unittest
from datetime import date,timedelta
from research import hw520_backfill as h
class T(unittest.TestCase):
    def test_mark(self):
        cal=[date(2026,12,14)+timedelta(days=i) for i in range(12) if (date(2026,12,14)+timedelta(days=i)).weekday()<5]
        s=[dict(date=d,open=100,high=105,low=97,close=102) for d in cal];s[3]=dict(s[3],high=125)
        m=h.mark(s,cal,cal[0]);self.assertEqual(m["entry_price"],100);self.assertTrue(m["closed"]);self.assertEqual(m["exit_reason"],"target")
        self.assertEqual(m["hit20_date"],str(cal[3]))
if __name__=="__main__":unittest.main()
