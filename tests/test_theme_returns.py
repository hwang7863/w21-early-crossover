import unittest
from research import theme_returns as m
class T(unittest.TestCase):
    def test_families_and_falls(self):
        self.assertEqual(m.families("정보보안/양자암호"),{"보안·양자"});self.assertEqual(m.families("우주항공"),{"우주항공"});self.assertEqual(m.families("개별 이슈"),set());self.assertEqual(m.families("2차전지/태양광"),{"2차전지","태양광·신재생"})
        L=m.listing([dict(date="d",themes=[dict(theme="로봇",stocks=[["a",-3.]]),dict(theme="방산주",stocks=[["b",5.],["c",-1.]])])]);self.assertEqual(L,[("d",{"방산"},{"b":5.})])
    def test_gaps_and_returns(self):
        s=[{"a"},{"a"},set(),{"a","b"},set(),set()];g,at=m.gaps(s);self.assertEqual(g,{"a":[2],"b":[]});self.assertEqual(m.returned(s,3),(1,1));self.assertEqual(m.returned(s,2),(1,3))
if __name__=="__main__":unittest.main()
