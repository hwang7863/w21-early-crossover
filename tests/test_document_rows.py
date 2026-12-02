import unittest
from research.historical_fact_review import document_rows

class DocumentRowsTest(unittest.TestCase):
    def test_tu_and_korean_encoding(self):
        raw='<?xml version="1.0" encoding="euc-kr"?><TABLE><TR><TU>영업이익</TU><TD>1,000</TD></TR></TABLE>'.encode("euc-kr")
        rows,d=document_rows(raw)
        self.assertEqual(rows,[["영업이익","1,000"]])
        self.assertEqual(d["cell_tags"],2)
    def test_tolerant_nested_text(self):
        rows,d=document_rows("<TABLE><TR><TD>매출<P>액</P></TD><TD>200</TD></TR></TABLE>".encode())
        self.assertEqual(rows,[["매출액","200"]])
    def test_no_numbers_inferred(self):
        rows,d=document_rows("<TR><TD>기타</TD><TD>100</TD></TR>".encode())
        self.assertEqual(rows,[])
