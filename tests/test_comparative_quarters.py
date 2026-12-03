import unittest

from research.historical_fact_review import comparative_quarters, normalize


def fact(name, amount, year, scope="ConsolidatedMember"):
    return {
        "tag": name,
        "value": str(amount),
        "unit": '<unit xmlns="http://www.xbrl.org/2003/instance">'
                '<measure>iso4217:KRW</measure></unit>',
        "context": f'''
            <context xmlns="http://www.xbrl.org/2003/instance"
                     xmlns:d="http://xbrl.org/2006/xbrldi">
                <entity><identifier>00000001</identifier></entity>
                <period>
                    <startDate>{year}-01-01</startDate><endDate>{year}-03-31</endDate>
                </period>
                <scenario>
                    <d:explicitMember dimension="ConsolidatedAndSeparateFinancialStatementsAxis">{scope}</d:explicitMember>
                </scenario>
            </context>
        ''',
    }


class ComparativeQuarterTests(unittest.TestCase):
    def find_comparison(self, prior):
        item = {
            "corp_code": "00000001",
            "received": "20260515",
            "report_name": "분기보고서 (2026.03)",
            "facts": [fact("Revenue", 130, 2026), fact("OperatingIncomeLoss", 10, 2026), *prior],
        }
        return comparative_quarters({"r": item}, {"r": normalize(item)}, "CFS")["r"]

    def test_same_receipt_comparative_is_attributed_to_current_filing_date(self):
        result = self.find_comparison([fact("Revenue", 100, 2025), fact("OperatingIncomeLoss", -2, 2025)])
        self.assertEqual(result["status"], "candidate_same_receipt_yoy")
        self.assertEqual(result["received"], "20260515")
        self.assertEqual(result["previous"]["values"], {"revenue": 100, "operating_profit": -2})
        self.assertEqual(result["current"]["period_end"], "2026-03-31")
        self.assertEqual(result["previous"]["period_end"], "2025-03-31")
        self.assertFalse(result["historical_eligible"])

    def test_other_statement_scope_does_not_fill_missing_profit(self):
        result = self.find_comparison([fact("Revenue", 100, 2025),
                                       fact("OperatingIncomeLoss", -2, 2025, "SeparateMember")])
        self.assertEqual(result["status"], "missing_or_conflicting_prior_year_facts")

    def test_conflicting_previous_revenue_does_not_produce_a_pair(self):
        result = self.find_comparison([fact("Revenue", 100, 2025), fact("Revenue", 110, 2025),
                                       fact("OperatingIncomeLoss", -2, 2025)])
        self.assertEqual(result["status"], "missing_or_conflicting_prior_year_facts")
