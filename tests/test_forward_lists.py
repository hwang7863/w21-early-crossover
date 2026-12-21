import json,tempfile,unittest
from pathlib import Path
from research import forward_log as f
class T(unittest.TestCase):
    def test_theme_list_signal_date_not_before_list(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.json";p.write_text(json.dumps(dict(checked_at_utc="2026-12-20T01:00:00+00:00",week="2026-12-18",
                short_list=[dict(code="KOSPI:1",name="가")])));old=f.THEME_PICK;f.THEME_PICK=p
            try:s=f.theme_list_signals({})
            finally:f.THEME_PICK=old
        self.assertEqual(s[0]["signal_date"],"2026-12-20");self.assertEqual(s[0]["rule"],"researcher_theme_list")
    def test_rejects(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"o.json";p.write_text(json.dumps(dict(picks=[],rejections=[dict(name="가",rejected_on="2026-12-19",owner_words="w")])))
            old=f.OWNER_PICKS;f.OWNER_PICKS=p
            try:s=f.owner_reject_signals({"KOSPI:1":"가"})
            finally:f.OWNER_PICKS=old
        self.assertEqual((s[0]["rule"],s[0]["code"],s[0]["signal_date"]),("owner_reject","KOSPI:1","2026-12-19"))
if __name__=="__main__":unittest.main()
