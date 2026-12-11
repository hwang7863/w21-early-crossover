import unittest
from research import xbrl_quarters as xq
from research import fundamentals

def rec(no,received,facts,code="000001"):
    return no,dict(corp_code="C1",stock_code=code,received=received,status="facts_extracted",facts=facts)

class TestBuild(unittest.TestCase):
    def setUp(self):
        q3=[["revenue","2021-07-01","2021-09-30","CFS",30],["operating_profit","2021-07-01","2021-09-30","CFS",-3],
            ["revenue","2021-01-01","2021-09-30","CFS",90],["operating_profit","2021-01-01","2021-09-30","CFS",-5],
            ["revenue","2020-07-01","2020-09-30","CFS",20],["operating_profit","2020-07-01","2020-09-30","CFS",-1]]
        fy=[["revenue","2021-01-01","2021-12-31","CFS",130],["operating_profit","2021-01-01","2021-12-31","CFS",3]]
        self.receipts=dict([rec("20211115000001","20211115",q3),rec("20220310000001","20220310",fy)])

    def test_three_month_and_q4_derivation(self):
        r=xq.build(self.receipts)
        got={(x["year"],x["quarter"]):(x["revenue"],x["operating_profit"],x["derivation"],x["available_on"]) for x in r}
        self.assertEqual(got[(2021,3)],(30,-3,"three_month_context","20211116"))
        self.assertEqual(got[(2020,3)],(20,-1,"three_month_context","20211116"))
        self.assertEqual(got[(2021,4)],(40,8,"cumulative_earlier_receipt","20220311"))

    def test_no_lookahead_and_turnaround(self):
        r=xq.build(self.receipts)
        before=fundamentals.features(r,"000001","20220310",require_verified=False)
        self.assertEqual((before["year"],before["quarter"]),(2021,3))
        after=fundamentals.features(r,"000001","20220311",require_verified=False)
        self.assertEqual((after["year"],after["quarter"]),(2021,4))
        self.assertTrue(after["turnaround_qoq"]);self.assertFalse(after["verified"])
        self.assertEqual(fundamentals.features(r,"000001","20220311")["status"],"unverified")

    def test_friday_receipt_available_monday(self):
        self.assertEqual(xq.next_weekday("20211112"),"20211115")

    def test_conflicting_duplicate_dropped(self):
        _,item=rec("1","20210101",[["revenue","2020-10-01","2020-12-31","CFS",1],["revenue","2020-10-01","2020-12-31","CFS",2],["operating_profit","2020-10-01","2020-12-31","CFS",5]])
        cell=xq.receipt_periods(item)["CFS"][("2020-10-01","2020-12-31")]
        self.assertEqual(cell,{"operating_profit":5})
if __name__=="__main__":unittest.main()
