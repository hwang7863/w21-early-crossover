import unittest
from research.unseen_test import judge,RULES,MIN_TRADES

def t(net):return dict(policy="p",outcomes={"p":dict(net=net)})

class TestUnseen(unittest.TestCase):
    def test_too_few(self):
        self.assertEqual(judge([t(.2)]*(MIN_TRADES-1),dict(p_mean=.01))["verdict"],"too_few_to_judge")
    def test_pass_needs_positive_mean_and_random_beat(self):
        tr=[t(.2)]*10+[t(-.07)]*15
        self.assertEqual(judge(tr,dict(p_mean=.01))["verdict"],"pass")
        self.assertEqual(judge(tr,dict(p_mean=.2))["verdict"],"fail")
        self.assertFalse(judge(tr,dict(p_mean=.01))["original_profit_share_condition"])
    def test_negative_mean_fails(self):
        self.assertEqual(judge([t(-.07)]*25,dict(p_mean=.01))["verdict"],"fail")
    def test_frozen_rules(self):
        self.assertEqual(RULES["R1_attention_earnings_market_w10"][1],"t20_w10")
        self.assertEqual(RULES["R2_leader_attention_w7"][1],"t20_w7")
        e=dict(kind="leader",attention=True,earnings="improving",index_above_ma100=False)
        self.assertFalse(RULES["R1_attention_earnings_market_w10"][0](e));self.assertTrue(RULES["R2_leader_attention_w7"][0](e))
if __name__=="__main__":unittest.main()
