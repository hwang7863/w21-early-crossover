import json,os,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest import mock
from research import historical_filings as hf

def fake_fetch(calls):
    def fetch(params):
        calls.append((params["bgn_de"],params["corp_cls"],params["page_no"]))
        n=f'{params["bgn_de"]}{params["corp_cls"]=="Y" and 1 or 2}{params["page_no"]:05d}'
        n=(n+"0"*14)[:14]
        item=dict(corp_code="00000001",corp_name="A",stock_code="000001",corp_cls=params["corp_cls"],rcept_no=n,rcept_dt=params["bgn_de"],report_nm="분기보고서 (2018.03)",rm="")
        return dict(status="000",page_no=params["page_no"],total_page=2,list=[item])
    return fetch

class TestAdvance(unittest.TestCase):
    def test_pages_markets_then_next_window(self):
        calls=[];state=dict(cursor=dict(day="2018-03-01",market=0,page=1),receipts={},complete=False)
        used=hf.advance(state,"k",date(2018,4,30),5,fake_fetch(calls))
        self.assertEqual(used,5)
        self.assertEqual(calls[:4],[("20180301","Y",1),("20180301","Y",2),("20180301","K",1),("20180301","K",2)])
        self.assertEqual(calls[4][0],"20180329")
        self.assertFalse(state["complete"])

    def test_segment_completes_at_last_day(self):
        calls=[];state=dict(cursor=dict(day="2018-03-01",market=0,page=1),receipts={},complete=False)
        hf.advance(state,"k",date(2018,3,10),50,fake_fetch(calls))
        self.assertTrue(state["complete"]);self.assertEqual(len(calls),4)

class TestMain(unittest.TestCase):
    def test_early_segment_runs_after_main_and_keeps_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            cwd=os.getcwd();os.chdir(d)
            try:
                Path("research/status").mkdir(parents=True)
                Path("research/status/historical_filings.json").write_text(json.dumps(dict(cursor=dict(day="2026-12-01",market=0,page=1),receipts={"x":1},complete=True)))
                calls=[]
                with mock.patch.dict(os.environ,{"DART_API_KEY":"k","W21_FILINGS_PAGES":"3"}):hf.main(fake_fetch(calls))
                s=json.loads(Path("research/status/historical_filings.json").read_text())
                self.assertEqual(len(calls),3);self.assertEqual(calls[0][0],"20180301")
                self.assertEqual(len(s["receipts"]),4);self.assertFalse(s["inventory_complete"])
                self.assertEqual(s["early"]["cursor"],dict(day="2018-03-01",market=1,page=2))
            finally:os.chdir(cwd)
if __name__=="__main__":unittest.main()
