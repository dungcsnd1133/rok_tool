import unittest
from unittest.mock import Mock
import cv2
from roklib.work import act, scan, ROOT, reference

class WorkTests(unittest.TestCase):
    def test_unverified_harvest(self):
        for end,expected in [(reference(),"repeated screen"),
                             (cv2.imread(str(ROOT/"shots/build_second.png")),"unknown")]:
            bot=Mock()
            bot.stop_requested.return_value=False
            bot.device.foreground.return_value="game/window"
            bot.device.screenshot.side_effect=[reference(),reference(),end]
            self.assertEqual(act(bot,"harvest","game","execute"),expected)
            bot.tap.assert_called_once()

    def test_changed_foreground(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.foreground.side_effect=["game/window","game/window","other/window"]
        bot.device.screenshot.return_value=reference()
        self.assertEqual(act(bot,"harvest","game","execute"),"screen changed")
        bot.tap.assert_not_called()

    def test_resource(self):
        hits,free = scan(reference())
        self.assertTrue(free)
        self.assertEqual(sorted(h[0] for h in hits), ['food','food','stone','wood'])
        self.assertFalse(scan(cv2.imread(str(ROOT/'shots/build_second.png')))[0])

    def test_sequences(self):
        for task,names in [('build-mill',['harvest_idle','build_menu','build_second']),
                           ('hero',['harvest_idle','hero_panel','hero_exp'])]:
            for mode,n in [('preview',0),('open',2),('execute',3)]:
                bot=Mock()
                bot.stop_requested.return_value=False
                bot.device.foreground.return_value='game/window'
                bot.device.screenshot.side_effect=[cv2.imread(str(ROOT/'shots'/(f+'.png'))) for f in names for _ in range(2)]
                act(bot,task,'game',mode)
                self.assertEqual(bot.tap.call_count,n)
