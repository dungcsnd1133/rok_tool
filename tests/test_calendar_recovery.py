import unittest
from unittest.mock import Mock,patch
from roklib import notices as n,recovery,auto

class CalendarRecovery(unittest.TestCase):
    def test_general_exit(self):
        for k in ("calendar_lohar","notice_calendar3"):
            i=n.sample(k)
            self.assertEqual(n.exit_event(i),("leave_calendar",1110,41))
            self.assertFalse(n.calendar_closed(i))
            bad=i.copy()
            bad[23:55,1093:1126]=0
            self.assertIsNone(n.calendar_exit(bad))
        self.assertIsNone(n.calendar_exit(n.sample("city6")))

    def test_recover(self):
        i=n.sample("calendar_lohar")
        city=n.sample("city6")
        bot=Mock(fast_ui=True)
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/main"
        with patch.object(recovery,"frame",return_value=i),patch.object(auto,"frame",side_effect=[i,i,i,city]):
            self.assertTrue(recovery.recover(bot,"game",resume=True))
            bot.tap.assert_called_once_with(1110,41,.08,"leave_calendar")

    def test_normal_close(self):
        i=n.sample("calendar_lohar")
        bot=Mock(fast_ui=True,dry_run=False)
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/main"
        with patch.object(n,"frame",return_value=i),patch.object(auto,"frame",side_effect=[i,i,n.sample("city6")]):
            n.run(bot,"game",None)
            bot.tap.assert_called_once_with(1110,41,.08,"leave_calendar")
