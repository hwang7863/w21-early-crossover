import unittest
from research import exploratory_reasons as r
class T(unittest.TestCase):
    def test_features(self):
        self.assertEqual(len(r.FEATURES),17);self.assertTrue(all(f in r.OWNER_POINT for f in r.FEATURES))
if __name__=="__main__":unittest.main()
