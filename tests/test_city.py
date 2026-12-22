import unittest
from unittest.mock import Mock, patch
import cv2
from roklib.city import ROOT, navigate, panel, run_city


def frame(name):
    return cv2.imread(str(ROOT / "shots" / (name+".png")))


class CityTest(unittest.TestCase):
    @patch("roklib.city.panel")
    def test_retry_missing_only_once(self, classify):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        bot.device.screenshot.return_value = frame("social_panel")
        classify.return_value = ("stop", "missing button")
        self.assertEqual(run_city(bot, "social", "game", "execute"), "stop")
        self.assertEqual(classify.call_count, 2)
        bot.tap.assert_not_called()

    def test_grow_wall_open(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        sequence = ["hall_requirements", "wall_selected", "wall_panel", "social_selected"]
        bot.device.screenshot.side_effect = [frame(f) for f in sequence for _ in range(2)] + [frame("social_panel")]
        self.assertEqual(run_city(bot, "grow-wall", "game", "open"), "ready")
        self.assertEqual([c.args[-1] for c in bot.tap.call_args_list],
                         ["follow", "open_upgrade", "follow", "open_upgrade"])

    def test_grow_preview(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        bot.device.screenshot.return_value = frame("hall_requirements")
        self.assertEqual(panel(frame("hall_requirements"), "hall", "grow")[1], "mill")
        self.assertEqual(run_city(bot, "grow", "game", "preview"), "follow")
        bot.tap.assert_not_called()

    def test_changed_navigation(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        bot.device.screenshot.side_effect = [frame("city_idle"), frame("wall_panel")]
        self.assertEqual(run_city(bot, "grow", "game", "execute"), "screen changed")
        bot.tap.assert_not_called()

    def test_navigation(self):
        for task in ("hall", "mill", "barracks", "infantry"):
            self.assertEqual(navigate(frame("city_idle"), task)[0], "select_"+task)
            screen = "barracks" if task == "infantry" else task
            action = navigate(frame(screen+"_selected"), task)
            self.assertEqual(action[0], "open_training" if task == "infantry" else "open_upgrade")

    def test_real_panels(self):
        self.assertEqual(panel(frame("hall_requirements"), "hall")[0], "stop")
        for task in ("mill", "barracks", "infantry"):
            with self.subTest(task=task):
                result = panel(frame(task+"_panel"), task)
                self.assertEqual(result[0], "ready", result)
                self.assertGreater(result[2], 910)

    def test_mock_execution(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        bot.device.screenshot.return_value = frame("mill_panel")
        run_city(bot, "mill", "game", "preview")
        bot.tap.assert_not_called()
        self.assertEqual(run_city(bot, "mill", "game", "execute"), "tap unverified")
        bot.tap.assert_called_once()
        self.assertGreater(bot.tap.call_args.args[0], 910)

    def test_changed_screen(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        bot.device.screenshot.side_effect = [frame("mill_panel"), frame("hall_requirements")]
        run_city(bot, "mill", "game", "execute")
        bot.tap.assert_not_called()
