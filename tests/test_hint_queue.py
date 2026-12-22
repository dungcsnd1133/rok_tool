from unittest import TestCase
from unittest.mock import Mock,patch
from types import SimpleNamespace
import time
from roklib import queues as q,speedups as s

class Hints(TestCase):
    def test_wall_stack(self):
        before=s.sample("wall_hint19")
        after=s.sample("wall_hint18")
        self.assertTrue(s._same_stack(before,after,254))
        self.assertEqual(s._suggestion(after,254),18)
        with patch.object(s,"read_text",return_value=[]):
            self.assertFalse(s._same_stack(before,after,254))

    def test_batch(self):
        im=s.sample('hint_x5')
        bot=Mock(dry_run=False,use_speedups=True)
        bot.device.foreground.return_value='game/activity'
        bot.device.screenshot.return_value=im
        bot.stop_requested.return_value=False
        self.assertEqual(s._suggestion(im,380),5)
        with patch.object(s,'frame',return_value=im),patch.object(s,'_clock_crop',return_value=1650):
            self.assertEqual(s._apply_hint(bot,'game',im,s.Boost(False,5),380,1660,time.monotonic()),5)
        bot.tap.assert_called_once_with(780,380,1.6,'speedup_x5')

    def test_time_recheck(self):
        im=s.sample('hint_x5')
        bot=Mock(dry_run=False,use_speedups=True)
        with patch.object(s,'frame',return_value=im),patch.object(s,'_clock_crop',return_value=1499):
            self.assertFalse(s._apply_hint(bot,'game',im,s.Boost(False,5),380,1660,time.monotonic()))
        bot.tap.assert_not_called()
        self.assertIsNone(s._suggestion(s.sample('speedlist'),254))

    def test_machine1_stock(self):
        bot=Mock()
        bot.device.serial='emulator-5554'
        stock=[SimpleNamespace(cx=x,cy=22,score=.8,norm='10 252') for x in (847,971)]
        self.assertTrue(q.affordable(bot,stock,9000))
        self.assertFalse(q.affordable(bot,stock,15000))
        self.assertFalse(q.affordable(bot,stock[:1],9000))
