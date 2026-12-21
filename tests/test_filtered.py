import unittest
from datetime import date
from research import exploratory_filtered as f
class T(unittest.TestCase):
    def test_ok(self):
        self.assertTrue(f.ok(dict(close=5000,listed_shares=3e7)))
        self.assertFalse(f.ok(dict(close=2900,listed_shares=1e9)))
        self.assertFalse(f.ok(dict(close=5000,listed_shares=1e7)))
        self.assertFalse(f.ok(dict(close=5000,listed_shares=None)))
    def test_sample_uses_signal_day(self):
        cal=[date(2024,1,4),date(2024,1,5),date(2024,1,8)]
        f.GATE.clear();f.GATE.add(("K:1","2024-01-05"))
        old=f._sample;f._sample=lambda *a:[dict(code="K:1",entry="2024-01-08"),dict(code="K:2",entry="2024-01-08")]
        try:out=f.sample([],cal,{},"","")
        finally:f._sample=old;f.GATE.clear()
        self.assertEqual([r["code"] for r in out],["K:1"])
if __name__=="__main__":unittest.main()
