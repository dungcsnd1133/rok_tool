import unittest
from unittest.mock import Mock, patch
import numpy as np
from roklib.auto import sample
from roklib import hall_goal as h
from roklib.ocr import read_text


class ThemedUpgradeTests(unittest.TestCase):
    """Device 1's hall 9 gold/era-themed upgrade hexagon must be followed."""

    def test_gold_upgrade_arrow_is_recognised(self):
        image = sample("theme_upgrade_arrow")
        self.assertEqual(h.green(image), ("open_upgrade", 399, 434))
        # Icon centre pixel is gold, not the usual green.
        b, g, r = map(int, image[434, 399])
        self.assertGreater(r, 180)
        self.assertLess(b, 90)

    def test_theme_branch_does_not_fire_on_ordinary_city_screens(self):
        for name in ("city6", "city_idle", "east_store", "south6", "mine_busy4"):
            with self.subTest(name=name):
                self.assertIsNone(h.green(sample(name)))
        # Standard green arrow keeps working.
        self.assertEqual(h.green(sample("mill_selected"))[0], "open_upgrade")

    def test_selected_hall_with_expanded_menu_uses_gold_arrow(self):
        image = sample("theme_upgrade_arrow")
        items = read_text(image)
        # With the bottom menu still collapsed the step restores the menu first.
        self.assertEqual(h.city_step(image, items), ("expand_city_menu", 1230, 669))
        # Once the menu is expanded (real frame m1_t1) the same hall is selected
        # and the next step is the gold arrow at the hall's actual position.
        opened = sample("city6").copy()
        # Use the live expanded-menu frame captured right after tapping the toggle.
        import cv2
        from pathlib import Path
        live = cv2.imread(str(Path(__file__).resolve().parents[1] / "shots" / "theme_upgrade_open.png"))
        self.assertIsNotNone(live)
        self.assertEqual(h.city_step(live, read_text(live)), ("arrow", h.HALL, 399, 434))


if __name__ == "__main__":
    unittest.main()
