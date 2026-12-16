import unittest,random
from datetime import date,timedelta
from research import exploratory_theme_quiet as tq

def bars(rows):
    d=date(2020,1,3)
    return [dict(week=d+timedelta(days=7*i),high=h,low=l,close=c,turnover=t) for i,(h,l,c,t) in enumerate(rows)]

class T(unittest.TestCase):
    def rows(self):
        r=[(105,95,100,10)]*8+[(102,90,95,10)]                    # base 90
        r+=[(115,95,112,40),(140,112,135,60),(150,130,140,50)]    # rise to 150 with heavy volume
        r+=[(142,132,136,20),(140,133,137,15)]                    # quiet
        return r
    def test_quiet_fires(self):
        b=bars(self.rows());self.assertIsNotNone(tq.quiet_check(b,len(b)-1))
    def test_not_quiet_when_volume_stays(self):
        r=self.rows();r[-1]=(140,133,137,45);r[-2]=(142,132,136,45);b=bars(r)
        self.assertIsNone(tq.quiet_check(b,len(b)-1))
    def test_not_when_gave_back(self):
        r=self.rows();r[-1]=(118,110,112,10);r[-2]=(120,112,115,15);b=bars(r)
        self.assertIsNone(tq.quiet_check(b,len(b)-1))
    def test_theme_peers(self):
        rng=random.Random(2);d=date(2020,1,3);by={}
        common=[rng.gauss(0,.05) for _ in range(60)]
        for c in range(25):
            p=100;bs=[]
            for k in range(60):
                p*=1+(common[k] if c<12 else rng.gauss(0,.05))+(0.02 if c<12 and k>=45 else 0)
                bs.append(dict(week=d+timedelta(days=7*k),close=p,turnover=20e9))
            by[f"KOSDAQ:{c:06d}"]=bs
        tq.build_theme(by)
        self.assertTrue(tq.THEME)
