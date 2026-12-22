import unittest
from unittest.mock import Mock,patch
import numpy as np
from roklib.auto import checked_tap


class VerifyTap(unittest.TestCase):
    def setUp(self):
        self.bot=Mock(dry_run=False)
        self.bot.device.serial="emulator-5554"
        self.bot.device.foreground.return_value="game/Main"
        self.bot.stop_requested.return_value=False
        self.img=np.zeros((720,1280,3),np.uint8)
        self.img[200:320,200:400]=200
        self.next=self.img.copy()
        self.next[200:320,200:400]=50
        self.action=lambda im: ("menu",300,260) if im[260,300,0]==200 else None

    def tap(self):
        return checked_tap(self.bot,"game",self.action,initial=self.img)

    def test_transition(self):
        with patch("roklib.auto.frame",side_effect=[self.img,self.next,self.next]):
            self.assertTrue(self.tap())
        self.bot.tap.assert_called_once()

    def test_flicker_then_frozen_blocks_retry(self):
        animation=self.img.copy()
        animation[:100]=220
        with patch("roklib.auto.frame",side_effect=[self.img,self.next]+[animation]*6),patch("roklib.recovery.review_error") as report:
            self.assertFalse(self.tap())
            self.assertFalse(self.tap())
        self.bot.tap.assert_called_once()
        report.assert_called_once()

    def test_other_device(self):
        self.bot.device.serial="other"
        with patch("roklib.auto.frame",side_effect=[self.img]):
            self.assertTrue(self.tap())
