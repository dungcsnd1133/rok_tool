import unittest
from roklib import guided as g, notices, support_auto
from roklib.auto import sample
import numpy as np

class Regression(unittest.TestCase):
    def test_shop_banner(self):
        im=np.zeros((720,1280,3),np.uint8)
        im[:630,:215]=sample('shop_sidebar')
        im[100:150,330:950]=255
        self.assertEqual(notices.notice(im),('leave_shop',39,39))
        self.assertEqual(support_auto._leave(im),('leave_shop',39,39))
        im[:70,:70]=0
        self.assertIsNone(notices.shop_exit(im))

    def test_board(self):
        im=sample('scope_board3').copy()
        self.assertEqual(g.axe(im)[0],'scope_refugee')
        im[295:370,320:402]=0
        self.assertEqual(g.axe(im)[0],'scope_axe')
        self.assertEqual(g.rescue_go(sample('scope_rescue3'))[0],'scope_rescue_go')
        self.assertIsNone(g.rescue_go(sample('scope_go')))
        self.assertTrue(g.village(sample('scope_village3')))
        self.assertIsNone(g.village(sample('scope_attack')))

    def test_rescue_popup_with_pointer_and_pulsing_button(self):
        im=sample('scout_rescue_live').copy()
        self.assertEqual(g.rescue_go(im),('scope_rescue_go',657,468))
        # Cyan alone must not be enough without the verified popup frame.
        im[132:180,433:520]=0
        self.assertIsNone(g.rescue_go(im))

    def test_late_reward(self):
        self.assertEqual(support_auto._leave(sample('chestwin6')),('dismiss_rewards',640,620))
        self.assertIsNone(notices.reward_overlay(sample('dailyshop6')))
