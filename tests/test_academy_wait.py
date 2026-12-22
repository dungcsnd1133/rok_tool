import unittest
from unittest.mock import Mock,patch
from pathlib import Path
import cv2
from roklib import swordsman as s

class Upgrade(unittest.TestCase):
    def test_timer(self):
        i=cv2.imread(str(Path(__file__).with_name('academy_timer.png')))
        # The fixture omits the HUD to exclude player data.
        with patch('roklib.speedups.city_visible',return_value=True):
            self.assertTrue(s.upgrading(i))
            bot=Mock(dry_run=False,stop_requested=lambda:False)
            bot.device.serial='emulator-5554'
            with patch.object(s,'frame',return_value=i),patch.object(s,'checked_tap',side_effect=lambda b,p,f,ready: ready(i)) as tap:
                self.assertEqual(s.run(bot,'game'),'waiting')
                self.assertEqual(tap.call_count,1)
            i[382:420]=0
            self.assertFalse(s.upgrading(i))
        self.assertFalse(s.upgrading(s.sample('iron_academy')))
