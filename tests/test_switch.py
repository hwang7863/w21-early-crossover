import unittest
from research.exploratory_switch import pairs,sequential_switch,RULES,value_at
from research.exploratory_breakout import COST

def trade(code,i,sessions,net,opens,earn="unknown",day="2024-01-01"):
    return dict(code=code,entry_date=day,surge=1,earnings=earn,name=code,i=i,exit_i=i+sessions,net=net,entry=opens[0],opens=opens)

class TestSwitch(unittest.TestCase):
    def setUp(self):
        self.a=trade("A",0,10,-.07,[100,98,96,94,92,90,90,90,90,90,93])
        self.b=trade("B",4,5,.195,[50]*6,day="2024-01-05")
    def test_value_at(self):
        self.assertAlmostEqual(value_at(self.a,4),.92)
    def test_pairs(self):
        r=pairs([self.a,self.b])
        self.assertEqual(len(r),1);self.assertAlmostEqual(r[0]["unreal"],-.08);self.assertEqual(r[0]["held"],4)
        self.assertAlmostEqual(r[0]["diff"],.92*(1-COST)*1.195-.93)
    def test_never_equals_plain_sequence(self):
        s=sequential_switch([self.a,self.b],RULES["never"])
        self.assertEqual(s["trades"],1);self.assertAlmostEqual(s["final_multiple"],.93)
    def test_switch_when_losing(self):
        s=sequential_switch([self.a,self.b],RULES["losing"])
        self.assertEqual(s["switches"],1);self.assertAlmostEqual(s["final_multiple"],.92*(1-COST)*1.195)
    def test_next_trade_after_exit(self):
        c=trade("C",11,3,.1,[10]*4,day="2024-01-20")
        s=sequential_switch([self.a,c],RULES["never"])
        self.assertEqual(s["trades"],2);self.assertAlmostEqual(s["final_multiple"],.93*1.1)
    def test_no_entry_on_exit_session(self):
        c=trade("C",10,3,.1,[10]*4,day="2024-01-19")
        self.assertEqual(sequential_switch([self.a,c],RULES["always"])["trades"],1)
if __name__=="__main__":unittest.main()
