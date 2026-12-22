import unittest

import cv2

from roklib.commander import decide, SHOTS


class CommanderTests(unittest.TestCase):
    def test_stages(self):
        for stage, (name, action) in enumerate([
            ("city_idle", "open_commander"),
            ("hero_panel", "open_exp"),
            ("hero_exp", "use_common_exp"),
        ]):
            img = cv2.imread(str(SHOTS / (name + ".png")))
            self.assertEqual(decide(img, stage)[0], action)
            self.assertIsNone(decide(img, (stage + 1) % 3))
            self.assertIsNone(decide(img // 2, stage))
            self.assertIsNone(decide(img[::2, ::2], stage))

    def test_other_panels(self):
        for name in ("infantry_panel", "hall_requirements", "s11_mail"):
            img = cv2.imread(str(SHOTS / (name + ".png")))
            for stage in range(3):
                self.assertIsNone(decide(img, stage))

    def test_reject_wrong_commander_or_book(self):
        for x, y in [(320, 125), (222, 380), (915, 395)]:
            img = cv2.imread(str(SHOTS / "hero_exp.png"))
            img[y:y+50, x:x+80] = 0
            self.assertIsNone(decide(img, 2))

