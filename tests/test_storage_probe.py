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
