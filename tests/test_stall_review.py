import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from roklib import recovery,hammer,hall_goal
from roklib.auto import sample

class Stall(unittest.TestCase):
    def test_two_devices(self):
        a,b=SimpleNamespace(),SimpleNamespace()
        im=sample("wall_social6")
        self.assertEqual([recovery.repeat_count(x,"check screen",im) for x in (a,a,b,a)],[1,2,1,3])
        self.assertEqual(recovery.repeat_count(a,"check screen",sample("hospital_preview")),1)
    def test_wall(self):
        im=sample("wall_social6")
        items=hall_goal.read_text(im)
        self.assertEqual(hall_goal.panel_step(im,items)[:2],("follow","NHAKETGIAO"))
        im[611:638,815:910]=0
        # Wall level 6 has one fixed social-center prerequisite.  Full-screen
        # OCR may lose this tiny red level line (view-1018e39e), so the exact
        # owner/level pair remains actionable without weakening other panels.
        self.assertEqual(hall_goal.panel_step(im,items)[:2],
                         ("follow","NHAKETGIAO"))
    def test_hospital(self):
        im=sample("hospital_preview").copy()
        self.assertEqual(hammer.hospital_preview(im),("place_hospital",718,147))
        im[81:117,612:657]=0
        self.assertIsNone(hammer.hospital_preview(im))
    def test_change(self):
        b=Mock()
        b.stop_requested.return_value=False
        im=sample("wall_social6")
        with patch.object(recovery,"frame",return_value=im),patch.object(recovery,"checked_tap",return_value=True) as tap:
            self.assertIsNone(recovery.change_strategy(b,"pkg","check screen"))
            self.assertEqual(recovery.change_strategy(b,"pkg","check screen"),"recovered")
            self.assertEqual(tap.call_count,1)
