import unittest
from research import forward_mark as f
class T(unittest.TestCase):
    def test_mark(self):
        r=f.mark(100,[dict(high=110,close=105),dict(high=121,close=119)]);self.assertTrue(r[1]);self.assertAlmostEqual(r[0],.195)
        r=f.mark(100,[dict(high=110,close=90)]);self.assertFalse(r[1]);self.assertAlmostEqual(r[0],-.105)
        self.assertIsNone(f.mark(100,[]))
    def test_summary(self):
        s=f.summarize([dict(name="a",result=.1,hit20=False),dict(name="b",result=-.2,hit20=False)])
        self.assertEqual((s["n"],s["win_rate"],s["worst"]),(2,50.0,"b"))
    def test_stock_table(self):
        d={"A":dict(name="a",code="A",entry_date="2026-12-14",entry=100,result=.195,hit20=True,rules={"r2","r1"}),
           "B":dict(name="b",code="B",entry_date="2026-12-18",entry=50,result=-.02,hit20=False,rules={"r1"})}
        t=f.stock_table(d);self.assertEqual([x["name"] for x in t],["b","a"]);self.assertEqual(t[1]["rules"],["r1","r2"]);self.assertEqual(t[1]["result_pct"],19.5)
        self.assertEqual(f.hit_date(100,[dict(date="1",high=110),dict(date="2",high=121)]),"2")
if __name__=="__main__":unittest.main()
