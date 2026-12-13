import unittest
from datetime import date
from research import dart_multi as dm

def row(corp,acct,scope,three,total,no):
    return dict(corp_code=corp,stock_code="123456",account_nm=acct,fs_div=scope,thstrm_amount=three,thstrm_add_amount=total,rcept_no=no,currency="KRW")

class TestMulti(unittest.TestCase):
    def shards(self):
        s={}
        s[(2024,1)]=dm.compact([row("C","매출액","CFS","100","100","20240515000001"),row("C","영업이익","CFS","10","10","20240515000001")])
        s[(2024,2)]=dm.compact([row("C","매출액","CFS","120","220","20240814000001"),row("C","영업이익","CFS","-5","5","20240814000001")])
        s[(2024,3)]=dm.compact([row("C","매출액","CFS","130","350","20241114000001"),row("C","영업이익","CFS","20","25","20241114000001")])
        s[(2024,4)]=dm.compact([row("C","매출액","CFS","500","","20250320000001"),row("C","영업이익","CFS","40","","20250320000001")])
        return s
    def test_quarters(self):
        recs,checks=dm.build(self.shards())
        q={r["quarter"]:r for r in recs}
        self.assertEqual(q[2]["revenue"],120);self.assertEqual(q[4]["revenue"],150);self.assertEqual(q[4]["operating_profit"],15)
        self.assertEqual(checks["agree"],4)
    def test_available_after_receipt(self):
        recs,_=dm.build(self.shards())
        q={r["quarter"]:r for r in recs}
        self.assertEqual(q[1]["available_on"],"20240516");self.assertEqual(q[4]["available_on"],"20250321")
    def test_amount(self):
        self.assertEqual(dm.amount("1,234"),1234);self.assertIsNone(dm.amount("-"));self.assertIsNone(dm.amount(""))
    def test_unknown_account_ignored(self):
        self.assertEqual(dm.compact([row("C","자산총계","CFS","1","1","20240515000001")]),{})
if __name__=="__main__":unittest.main()

class TestWithFeatures(unittest.TestCase):
    def test_lookup_works_with_fundamentals(self):
        from research.exploratory_earnings import earnings_lookup
        recs,_=dm.build(TestMulti().shards())
        f=earnings_lookup(recs)("123456","20250401")
        self.assertIsNotNone(f);self.assertEqual((f["year"],f["quarter"]),(2024,4))
        self.assertIsNone(earnings_lookup(recs)("123456","20240501"))
