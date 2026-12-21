import unittest
from research.storage_probe import to_columns,from_columns,sizes
class T(unittest.TestCase):
    def test_roundtrip(self):
        rows=[{"BAS_DD":"20200102","ISU_CD":"A%d"%i,"TDD_CLSPRC":"1,%03d"%i} for i in range(50)]
        self.assertEqual(from_columns(to_columns(rows)),rows)
        self.assertIn("col_gzip9",sizes(rows))
    def test_mixed_keys(self):
        self.assertIsNone(to_columns([{"a":1},{"b":2}]))
if __name__=="__main__": unittest.main()

class Reader(unittest.TestCase):
    def test_ingest_reads_column_payload(self):
        import gzip,json
        from research.ingest import decode_snapshot
        from research.codec import compact_columns
        rows=[{"BAS_DD":"20250102","ISU_CD":"A%d"%i,"ISU_NM":"x","TDD_OPNPRC":"10","TDD_HGPRC":"12","TDD_LWPRC":"9","TDD_CLSPRC":"11","ACC_TRDVAL":"100"} for i in range(5)]
        a=list(decode_snapshot("KOSPI","20250102",gzip.compress(json.dumps(rows).encode()),5,True))
        b=list(decode_snapshot("KOSPI","20250102",gzip.compress(json.dumps(compact_columns(rows)).encode()),5,True))
        self.assertEqual(a,b)
