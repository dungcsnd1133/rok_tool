import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from roklib.recovery import invite,supervise
from roklib.auto import sample
from roklib.adb import ADBError

class RecoveryTests(unittest.TestCase):
    def test_vietnamese_animated_start_screen_uses_text_guards(self):
        from roklib.recovery import start_screen
        import numpy as np
        image=np.zeros((720,1280,3),dtype=np.uint8)
        labels=[SimpleNamespace(score=.83,norm="NHAN DE BAT DAU",cx=640,cy=604),
                SimpleNamespace(score=.86,norm="PHIEN BAN 1 1 14 22",cx=1174,cy=32)]
        with patch("roklib.recovery.same",return_value=False), \
             patch("roklib.recovery.read_text",return_value=labels):
            self.assertEqual(start_screen(image),("start_game",640,602))
            labels.pop()
            self.assertIsNone(start_screen(image))

    def test_vn_victory_requires_home_button(self):
        from roklib.military_auto import _home
        im=sample("victory_vn1").copy()
        self.assertEqual(_home(im),("victory_home",514,609))
        im[580:640,420:610]=0
        self.assertIsNone(_home(im))

    def test_book_before_and_after_tutorial(self):
        from roklib.hall_goal import open_book
        im=sample("city6").copy()
        with patch("roklib.hall_goal.city_visible",return_value=True):
            self.assertEqual(open_book(im),("quests",43,238))
            im[147:187,20:56]=im[220:260,20:56]
            im[220:260,20:56]=0
            self.assertEqual(open_book(im),("quests",43,165))

    def test_wait_for_skill_animation(self):
        from roklib import roster
        bot=Mock()
        with patch.object(roster,"frame",side_effect=[sample(k) for k in
                ("dailyshop6","sarka_success","sun_skill3","lance6")]), \
             patch.object(roster,"checked_tap",return_value=True) as tap:
            self.assertTrue(roster.finish_skills(bot,"game"))
            self.assertEqual(tap.call_count,2)

    def test_campaign_recovery(self):
        from roklib.recovery import recover
        for result in ("now","s28_after_bot_run1"):
            bot=Mock()
            bot.stop_requested.return_value=False
            bot.device.foreground.return_value="game/Activity"
            bot.device.screenshot.side_effect=[sample(k) for k in
                [result]*4+["s07_after_afk_claim"]*3+["city_idle"]]
            self.assertTrue(recover(bot,"game"))
            self.assertEqual([c.args[3] for c in bot.tap.call_args_list],
                             [result,"s07_after_afk_claim"])

    def test_unknown_screen_no_tap(self):
        from roklib.recovery import recover
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/Activity"
        bot.device.screenshot.return_value=sample("dailyshop6")
        self.assertFalse(recover(bot,"game"))
        bot.tap.assert_not_called()

    def test_first_purchase_shop_uses_verified_back_control(self):
        from roklib import recovery
        bot=Mock()
        image=sample("dailyshop6")
        with patch.object(recovery,"frame",return_value=image), \
             patch.object(recovery,"checked_tap",return_value=True) as tap, \
             patch("roklib.notices.shop_exit",return_value=("leave_shop",39,39)) as identify:
            self.assertTrue(recovery.recover(bot,"game"))
        self.assertIs(tap.call_args.args[2],identify)

    def test_only_close_invitation(self):
        self.assertEqual(invite(sample("invite6")),("dismiss_invitation",875,133))
        self.assertIsNone(invite(sample("care6")))
    def test_preview_never_launches(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        with patch("roklib.hall_goal.run_goal",return_value="preview"):
            self.assertEqual(supervise(bot,"game",False),"preview")
        bot.device.shell.assert_not_called()
    def test_offline_retry(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.serial="emulator-5554"
        bot.device.foreground.side_effect=[ADBError(), "game/Activity"]
        with patch("roklib.hall_goal.run_goal",return_value="completed"),patch("roklib.recovery.recover"):
            self.assertEqual(supervise(bot,"game",True),"completed")
        bot.device.ensure_connected.assert_called_once_with(None)
