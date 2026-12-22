import unittest
from roklib.notices import notice, sample
from roklib.hammer import claim

class NoticeTests(unittest.TestCase):
    def test_mail_badge_independent_of_count(self):
        from roklib.notices import badges
        im=sample("badges6").copy()
        im[635:650,1153:1166]=(0,0,220)
        self.assertIn(("mail",1128,670),badges(im))
        im[630:654,1145:1173]=0
        self.assertNotIn(("mail",1128,670),badges(im))
        self.assertIn(("events",1220,85),badges(im))

    def test_fast_button_keeps_double_check(self):
        from unittest.mock import Mock,patch
        from roklib.auto import checked_tap
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/window"
        with patch("roklib.auto.frame",side_effect=[1,1,2]):
            self.assertTrue(checked_tap(bot,"game",lambda i:("open",1,2),ready=lambda i:i==2))
        bot.sleep.assert_not_called()
        with patch("roklib.auto.frame",side_effect=[1,2]):
            self.assertFalse(checked_tap(bot,"game",lambda i:("open",i,2),ready=bool))
        bot.tap.assert_called_once()

    def test_ready_waits_through_stale_sdk_frames_without_retapping(self):
        from unittest.mock import Mock,patch
        from roklib.auto import checked_tap
        bot=Mock(fast_ui=True)
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/window"
        # Two frames verify the target; eight stale post-tap SDK frames then
        # precede the ADB frame that proves the transition completed.
        with patch("roklib.auto.frame",side_effect=[1,1]+[1]*8+[2]):
            self.assertTrue(checked_tap(bot,"game",lambda i:("claim",1,2),
                                        ready=lambda i:i==2))
        bot.tap.assert_called_once_with(1,2,.08,"claim")
    def test_daily(self):
        self.assertEqual(claim(sample('glow6'))[0],'daily_chest')
        self.assertEqual(claim(sample('chestwin6'))[0],'dismiss_rewards')
        self.assertIsNone(claim(sample('decor6')))

    def test_event(self):
        for name,action in [('novice6','event_reward'),('explorer6','free_track'),('start6','hall_rewards'),('startwin6','confirm_rewards'),('report6','system_mail')]:
            with self.subTest(name=name):
                self.assertEqual(notice(sample(name))[0],action)
        self.assertNotEqual(notice(sample('claimed6'))[0],'free_track')
        self.assertIsNone(notice(sample('decor6')))
