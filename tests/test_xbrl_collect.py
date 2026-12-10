import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

import research.xbrl_collect as xc

INSTANCE = """<?xml version="1.0" encoding="utf-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
 xmlns:ifrs-full="http://xbrl.ifrs.org/taxonomy/2021-03-24/ifrs-full" xmlns:dart="http://dart.fss.or.kr/2021">
 <xbrli:context id="Q_CFS"><xbrli:entity><xbrli:identifier scheme="x">00123456</xbrli:identifier>
  <xbrli:segment><xbrldi:explicitMember dimension="ifrs-full:ConsolidatedAndSeparateFinancialStatementsAxis">ifrs-full:ConsolidatedMember</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2023-07-01</xbrli:startDate><xbrli:endDate>2023-09-30</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="Q_OFS"><xbrli:entity><xbrli:identifier scheme="x">00123456</xbrli:identifier>
  <xbrli:segment><xbrldi:explicitMember dimension="ifrs-full:ConsolidatedAndSeparateFinancialStatementsAxis">ifrs-full:SeparateMember</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2023-07-01</xbrli:startDate><xbrli:endDate>2023-09-30</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="SEG"><xbrli:entity><xbrli:identifier scheme="x">00123456</xbrli:identifier>
  <xbrli:segment><xbrldi:explicitMember dimension="ifrs-full:SegmentsAxis">x:A</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
  <xbrli:period><xbrli:startDate>2023-07-01</xbrli:startDate><xbrli:endDate>2023-09-30</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="OTHER"><xbrli:entity><xbrli:identifier scheme="x">99999999</xbrli:identifier></xbrli:entity>
  <xbrli:period><xbrli:startDate>2023-07-01</xbrli:startDate><xbrli:endDate>2023-09-30</xbrli:endDate></xbrli:period></xbrli:context>
 <xbrli:context id="I"><xbrli:entity><xbrli:identifier scheme="x">00123456</xbrli:identifier></xbrli:entity>
  <xbrli:period><xbrli:instant>2023-09-30</xbrli:instant></xbrli:period></xbrli:context>
 <xbrli:unit id="KRW"><xbrli:measure>iso4217:KRW</xbrli:measure></xbrli:unit>
 <xbrli:unit id="USD"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
 <ifrs-full:Revenue contextRef="Q_CFS" unitRef="KRW" decimals="-6">1000000</ifrs-full:Revenue>
 <dart:OperatingIncomeLoss contextRef="Q_CFS" unitRef="KRW" decimals="-6">-50000</dart:OperatingIncomeLoss>
 <ifrs-full:Revenue contextRef="Q_OFS" unitRef="KRW">800000</ifrs-full:Revenue>
 <ifrs-full:Revenue contextRef="SEG" unitRef="KRW">1</ifrs-full:Revenue>
 <ifrs-full:Revenue contextRef="OTHER" unitRef="KRW">2</ifrs-full:Revenue>
 <ifrs-full:Revenue contextRef="I" unitRef="KRW">3</ifrs-full:Revenue>
 <ifrs-full:Revenue contextRef="Q_CFS" unitRef="USD">4</ifrs-full:Revenue>
</xbrli:xbrl>"""


def archive():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("entity00123456_2023-09-30.xbrl", INSTANCE)
        z.writestr("readme.txt", "x")
    return buf.getvalue()


class TestXbrlCollect(unittest.TestCase):
    def test_parse_keeps_only_scoped_krw_duration_facts(self):
        r = xc.parse_archive(archive(), "00123456")
        self.assertEqual(r["status"], "facts_extracted")
        self.assertEqual(r["facts"], [
            ["operating_profit", "2023-07-01", "2023-09-30", "CFS", -50000],
            ["revenue", "2023-07-01", "2023-09-30", "CFS", 1000000],
            ["revenue", "2023-07-01", "2023-09-30", "OFS", 800000],
        ])

    def test_api_error_payload(self):
        r = xc.parse_archive(b"<result><status>013</status></result>", "00123456")
        self.assertEqual(r, dict(status="api_no_archive", api_status="013"))

    def test_report_codes(self):
        self.assertEqual(xc.report_code("분기보고서 (2023.09)"), "11014")
        self.assertEqual(xc.report_code("[기재정정]사업보고서 (2022.12)"), "11011")
        self.assertIsNone(xc.report_code("반기보고서 (2023.12)"))

    def test_main_resumes_and_shards(self):
        inv = dict(checked_at_utc="t", complete=False, receipts={
            "20231114000001": dict(corp_code="00123456", stock_code="000001", corp_cls="K", rcept_no="20231114000001", rcept_dt="20231114", report_nm="분기보고서 (2023.09)"),
            "20240315000002": dict(corp_code="00123456", stock_code="000001", corp_cls="K", rcept_no="20240315000002", rcept_dt="20240315", report_nm="사업보고서 (2023.12)"),
            "20240316000003": dict(corp_code="00999999", stock_code="", corp_cls="E", rcept_no="20240316000003", rcept_dt="20240316", report_nm="사업보고서 (2023.12)"),
        })
        calls = []

        def fetcher(receipt, code, key):
            calls.append(receipt)
            return archive()
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                Path("research/status").mkdir(parents=True)
                Path("research/status/historical_filings.json").write_text(json.dumps(inv))
                os.environ["DART_API_KEY"] = "dummy"
                xc.main(fetcher)
                self.assertEqual(sorted(calls), ["20231114000001", "20240315000002"])
                s = json.loads(Path("research/status/xbrl_facts/summary.json").read_text())
                self.assertEqual((s["eligible"], s["processed"], s["remaining"]), (2, 2, 0))
                self.assertTrue(Path("research/status/xbrl_facts/2023.json").exists())
                xc.main(fetcher)
                self.assertEqual(len(calls), 2)  # nothing refetched
            finally:
                os.environ.pop("DART_API_KEY", None)
                os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
