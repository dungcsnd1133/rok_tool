import unittest
from types import SimpleNamespace as Obj
from unittest.mock import Mock,patch
import numpy as np
from roklib import speedups as s,quest_loop as q
from roklib.quest_planner import QuestPlanner

class Pilot(unittest.TestCase):
    def test_timer_not_button(self):
        bot=Mock()
        bot.device.serial="emulator-5554"
        with patch.object(s,"close",return_value=True),patch.object(s,"_clock_crop",side_effect=[899,600,900,200]),patch.object(s,"checked_tap",side_effect=lambda b,p,f,ready:ready(None)):
            self.assertEqual([s._spend_tap(bot,"g",None,900,300) for _ in range(4)],[False,True,False,False])

    def test_second_row(self):
        im=q.sample("quest20").copy()
        for cy in (398,532):
            im[cy-17:cy+16,949:1058]=im[218:251,949:1058]
        lines=[Obj(norm="NANGHOCVIENLENCAP8",x=320,cy=368,score=.99),Obj(norm="NANGTUONGTHANHLENCAP7",x=320,cy=502,score=.99)]
        with patch.object(q,"read_text",return_value=lines),patch.object(q,"close_quests",return_value=("close_quests",1091,82)):
            plan=QuestPlanner()
            plan.record(("HOCVIEN",8),0,False,True)
            self.assertEqual(plan.choose(im,"blocked",None,5)[3],("quest_TUONGTHANH_7",1002,532))

    def test_stop_at_bottom(self):
        b=Mock()
        b._side_scan_end=float("inf")
        b.stop_requested.return_value=False
        b.device.foreground.return_value="game/activity"
        im=np.zeros((720,1280,3),np.uint8)
        with patch.object(q,"close_quests",return_value=("close_quests",1091,82)),patch.object(q,"reward",return_value=None),patch.object(q,"frame",return_value=im):
            self.assertIsNone(q.more_sides(b,"game",im,Mock())[1])
            b.device.swipe.assert_called_once()

    def test_iron_button(self):
        self.assertEqual(s.iron_button(q.sample("iron_busy")),("iron_speedups",800,152))
        self.assertIsNone(s.iron_button(q.sample("iron_active")))

    def test_item_type(self):
        with patch.object(s,"_owned",return_value=True),patch.object(s,"_use_button",return_value=True):
            items=[Obj(cx=423,cy=227,score=.99,norm="TANGTOCNGHIENCUU5PHUT"),Obj(cx=610,cy=254,score=.95,norm="XUONG5PHUT")]
            self.assertFalse(s._rows(None,items))
            self.assertEqual(s._rows(None,items,research=True),{s.Boost(False,5):254})
            items[0].norm="TANGTOCXAYDUNG5PHUT"
            self.assertFalse(s._rows(None,items,research=True))

    def test_hall10_missing_go_text(self):
        from roklib.hall_goal import panel_step
        def label(t,x,y):
            return Obj(norm=t,cx=x,cy=y,score=.89)
        items=[label("NANGTOATHICHINHLENCAP10",637,85),
               label("TUONGTHANHCAP",766,606),label("HOCVIENCAPDO9",965,614)]
        i=q.sample("hall_requirements").copy()
        self.assertEqual(panel_step(i,items),("follow","TUONGTHANH",764,574))
        self.assertIsNone(panel_step(i,items,"HOCVIEN"))
        self.assertIsNone(panel_step(i,items[:-1]))
        i[555:593,711:817]=0
        self.assertIsNone(panel_step(i,items))
