import unittest
from datetime import date,timedelta
from decimal import Decimal as D
from research.pilot import audit

def row(day,market,code,price,quality='ok_raw'):
    return dict(date=date(2026,11,20)+timedelta(days=day),market=market,code=code,close=D(price),turnover=D(100),quality=quality)
class Pilot(unittest.TestCase):
    def test_changes(self):
        a=[row(0,'KOSPI','A',100),row(0,'KOSDAQ','B',100),row(0,'KOSDAQ','C',100),row(1,'KOSPI','A',110),row(1,'KOSDAQ','B',90),row(1,'KOSDAQ','C',100)]
        r=audit(a); c=r['changes'][0]
        self.assertEqual((c['up'],c['down'],c['flat'],c['valid_pairs']),(1,1,1,3));self.assertEqual(D(c['raw_mean_change']),0);self.assertEqual(D(r['daily'][0]['turnover']),300)
    def test_duplicates(self):
        a=row(0,'KOSPI','A',100)
        with self.assertRaises(ValueError): audit([a,a])
    def test_missing(self):
        a=[row(0,'KOSPI','A',100),row(0,'KOSDAQ','B',100),row(1,'KOSPI','A',100),row(1,'KOSDAQ','C',100)]
        c=audit(a)['changes'][0];self.assertEqual((c['new_codes'],c['missing_codes'],c['matched']),(1,1,1))
    def test_invalid(self):
        a=[row(0,'KOSPI','A',100),row(0,'KOSDAQ','B',100),row(1,'KOSPI','A',0,'invalid'),row(1,'KOSDAQ','B',100)]
        r=audit(a);self.assertEqual(r['changes'][0]['valid_pairs'],1);self.assertEqual(D(r['daily'][1]['turnover']),100)
    def test_partial_market(self):
        r=audit([row(0,'KOSPI','A',100)]);self.assertEqual(r['days'],0);self.assertEqual(len(r['excluded_single_market_dates']),1)
    def test_seven_days(self):
        a=[row(i,m,m,100+i) for i in range(9) for m in ('KOSPI','KOSDAQ')];r=audit(a);self.assertEqual((r['days'],len(r['changes'])),(7,6))
    def test_empty(self):
        self.assertEqual(audit([])['days'],0)
if __name__=='__main__': unittest.main()
