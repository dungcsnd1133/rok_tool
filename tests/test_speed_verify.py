import unittest
from unittest.mock import Mock,patch
from roklib import speedups as s,recovery
from roklib.auto import sample

class Verify(unittest.TestCase):
    def test_offer(self):
        i=sample("elite_offer").copy()
        self.assertEqual(recovery.portrait_offer(i),("close_elite_offer",1115,82))
        i[48:123,1061:1152]=0
        self.assertIsNone(recovery.portrait_offer(i))

    def run_case(self,clocks):
        b=Mock(fast_ui=True,dry_run=False,use_speedups=True)
        b.stop_requested.return_value=False
        with (patch.object(s,"frame",return_value=sample("elite_offer")),
              patch.object(s,"arrow",return_value=True),
              patch.object(s,"close",return_value=True),
              patch.object(s,"read_text",return_value=[]),
              patch.object(s,"_clock_crop",side_effect=clocks),
              patch.object(s,"_fast_page",return_value=(s.Boost(False,1),300)),
              patch.object(s,"_apply",return_value=True) as apply,
              patch.object(s,"checked_tap",return_value=True),
              patch("roklib.hall_goal.selected",return_value="TUONGTHANH"),
              patch.object(recovery,"review_error") as report):
            result=s.use(b,"game")
            return result,b.boost_verified,apply.call_count,report.call_count

    def test_verified(self):
        self.assertEqual(self.run_case([120,59]),(True,1,1,0))
    def test_stale(self):
        self.assertEqual(self.run_case([120,119,118]),(False,0,1,1))
    def test_unreadable(self):
        self.assertEqual(self.run_case([None]*3),(False,0,0,1))
    def test_retry(self):
        self.assertEqual(self.run_case([None,120,60]),(True,1,1,0))
    def test_short(self):
        self.assertEqual(self.run_case([39]),(False,0,0,0))
