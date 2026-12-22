import unittest
import cv2

from roklib.construction import SHOTS, decide


def shot(name):
    return cv2.imread(str(SHOTS / (name + ".png")))


class ConstructionTests(unittest.TestCase):
    def test_sequence(self):
        target = "Nhà máy gỗ"
        self.assertEqual(decide(shot("city_idle"), target), ("build_open", 58, 540))
        self.assertEqual(decide(shot("build_menu"), target), ("build_select", 265, 414))
        self.assertEqual(decide(shot("build_clear"), target, selected_target=target),
                         ("build_confirm", 774, 144))

    def test_wrong_target_or_stage(self):
        for name in ("s21_after_bubble_click", "build_clear", "build_place", "mill_selected"):
            self.assertIsNone(decide(shot(name), "mill"), name)
        self.assertIsNone(decide(shot("build_menu"), "Nông trại"))
        self.assertIsNone(decide(shot("build_clear"), "mill", selected_target="Nông trại"))
        for name in ("s21_after_bubble_click", "build_place"):
            self.assertIsNone(decide(shot(name), "mill", selected_target="mill"))

    def test_changed_price_or_unsafe(self):
        menu = shot("build_menu")
        menu[590:640, 220:300] = 0
        self.assertIsNone(decide(menu, "mill"))
        for x,y in ((774,144), (696,351), (690,260)):
            img = shot("build_clear")
            img[y-20:y+20, x-30:x+30] = (0, 0, 255)
            self.assertIsNone(decide(img, "mill", selected_target="mill"))
