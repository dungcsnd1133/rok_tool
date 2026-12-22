import unittest
from roklib.hall_goal import quest_go,sample
from roklib.hammer import claim,daily_tab

class PriorityTests(unittest.TestCase):
    def test_hall_selection_mismatch_is_retried_without_tap(self):
        from roklib.hall_goal import hall_selection_retry
        retries,exhausted=hall_selection_retry(0)
        self.assertEqual((retries,exhausted),(1,False))
        self.assertEqual(hall_selection_retry(1),(2,False))
        self.assertEqual(hall_selection_retry(2),(3,True))

    def test_quest_sheet_waits_through_open_animation(self):
        from unittest.mock import Mock,patch
        from roklib import hall_goal as h
        bot=Mock()
        bot.stop_requested.return_value=False
        unknown=sample("city6")
        sheet=sample("quest_main15")
        with patch.object(h,"frame",side_effect=[unknown,unknown,sheet]):
            self.assertIs(h.wait_quest_sheet(bot,"game"),sheet)
        self.assertEqual(bot.sleep.call_count,2)

    def test_hall_loop_advances_followup_advisor_story(self):
        """Regression for view-3f041040 after the first story page advanced."""
        from unittest.mock import Mock,patch
        from roklib import hall_goal as h
        image=sample("advisor_stage40")
        bot=Mock()
        with patch.object(h,"checked_tap",return_value=True) as tap:
            self.assertTrue(h.advance_advisor(bot,"game",image))
        tap.assert_called_once()
        self.assertIs(tap.call_args.args[0],bot)
        self.assertEqual(tap.call_args.args[1],"game")
        self.assertFalse(h.advance_advisor(bot,"game",sample("battle18")))

    def test_unknown_city_view_collapses_recognized_command_menu(self):
        """Regression for view-37c22479: don't exhaust misses behind the menu."""
        from roklib.city import read_text
        from roklib.hall_goal import city_step
        from roklib.pilot2 import collapse_menu
        image=sample("city6").copy()
        # Preserve the two city anchors and expanded bottom menu, but emulate
        # a camera position where no supported building anchor is visible.
        image[:620,190:1110]=0
        self.assertIsNone(city_step(image,read_text(image)))
        self.assertEqual(collapse_menu(image),("collapse_city_menu",1230,669))

    def test_unknown_city_with_collapsed_menu_is_safe_to_recenter(self):
        """Regression for view-29730b78 after its menu was collapsed."""
        from roklib.city import read_text
        from roklib.hall_goal import city_step,collapsed_unknown_city
        from roklib.pilot2 import expand_menu
        image=sample("city6").copy()
        # Remove the recognized expanded command and hall/building anchors.
        image[650:720,700:830]=image[500:570,700:830]
        image[645:685,1095:1160]=0
        image[:620,190:1110]=0
        self.assertIsNone(city_step(image,read_text(image)))
        self.assertEqual(expand_menu(image),("expand_city_menu",1230,669))
        self.assertTrue(collapsed_unknown_city(image))

    def test_selected_hall_with_collapsed_menu_is_restored(self):
        """A collapsed action bar must not strand a still-selected hall."""
        from unittest.mock import patch
        import numpy as np
        from roklib import hall_goal as h
        image=np.zeros((720,1280,3),dtype=np.uint8)
        with patch.object(h,"construction_time",return_value=None), \
             patch.object(h,"selected",return_value=h.HALL), \
             patch("roklib.pilot2.expand_menu",
                   return_value=("expand_city_menu",1230,669)):
            self.assertEqual(h.city_step(image,[]),
                             ("expand_city_menu",1230,669))

    def test_city_after_barracks(self):
        from roklib.hall_goal import east_view,find_hall,quest_building
        east=sample('east_store')
        self.assertTrue(east_view(east))
        self.assertEqual(quest_building(east),'NHAKHO')
        center=sample('center_night6')
        self.assertFalse(east_view(center))
        self.assertEqual(find_hall(center)[0],'select_hall')
        sheet=sample('store_quest4')
        self.assertEqual(quest_go(sheet,'NHAKHO')[2],233)
        self.assertEqual(quest_go(sheet,'THAPCANH')[2],399)
        self.assertIsNone(quest_go(sheet,'DOANHTRAI'))
        self.assertIsNone(quest_go(sheet,'NONGTRAI'))

    def test_upgrade_animation_and_changed_panel(self):
        from unittest.mock import Mock,patch
        from roklib import hall_goal as h
        step=("upgrade","DOANHTRAI",3,57,986,535)
        im=sample("mill_panel").copy()
        im[510:580,920:1050]=(230,165,20)
        glow=im.copy()
        glow[510:580,920:1050]=255
        changed=im.copy()
        changed[52:114,405:890]=255-im[52:114,405:890]
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/activity"
        with patch.object(h,"read_text",return_value=[]):
            with patch.object(h,"panel_step",side_effect=[step,step]), \
                 patch.object(h,"frame",side_effect=[im,glow,im,im]):
                self.assertTrue(h.confirmed(bot,"game",step))
            with patch.object(h,"panel_step",side_effect=[step,("upgrade","NONGTRAI",3,57,986,535)]), \
                 patch.object(h,"frame",side_effect=[im,changed,changed]):
                self.assertFalse(h.confirmed(bot,"game",step))
        bot.tap.assert_called_once_with(986,535,2.2,"upgrade")

    def test_upgrade_rechecks_after_wide_title_animation(self):
        from unittest.mock import Mock,patch
        from roklib import hall_goal as h
        step=("upgrade","DOANHTRAI",2,21,987,535)
        im=sample("mill_panel").copy()
        im[510:580,920:1050]=(230,165,20)
        animated=im.copy()
        animated[52:114,405:890]=255-im[52:114,405:890]
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/activity"
        with patch.object(h,"read_text",return_value=[]), \
             patch.object(h,"panel_step",side_effect=[step,step]), \
             patch.object(h,"frame",side_effect=[im,animated,im,im]):
            self.assertTrue(h.confirmed(bot,"game",step))
        bot.tap.assert_called_once_with(987,535,2.2,"upgrade")

    def test_busy(self):
        from roklib.hall_goal import busy_close,busy_seconds
        from types import SimpleNamespace
        self.assertEqual(busy_close(sample("builder_wait")),("close_busy",1091,82))
        self.assertIsNone(busy_close(sample("mill_panel")))
        item=SimpleNamespace(cx=618,cy=314,score=.9,norm="THOIGIANCONLAI 00 05 34")
        self.assertEqual(busy_seconds([item]),334)
        self.assertEqual(busy_seconds([]),60)

    def test_main(self):
        im=sample("quest_main15")
        self.assertEqual(claim(im)[0],"claim_main")
        self.assertIsNone(quest_go(im,"NONGTRAI"))
        self.assertTrue(daily_tab(im))

    def test_go(self):
        im=sample("farm_quest4")
        self.assertIsNone(claim(im))
        self.assertEqual(quest_go(im,"NONGTRAI")[2],233)
        self.assertEqual(quest_go(im,"DOANHTRAI")[2],399)
        self.assertIsNone(quest_go(sample("daily6"),"NONGTRAI"))
