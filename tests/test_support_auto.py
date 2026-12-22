import unittest
from unittest.mock import patch

from roklib import support_auto as sa
from roklib.auto import sample
from roklib.ocr import OCRItem, normalize_text


class Fake:
    dry_run = False

    def __init__(self, *names):
        self.device = self
        self.frames = list(names)
        self.actions = []

    def foreground(self):
        return "game/activity"

    def stop_requested(self):
        return False

    def screenshot(self):
        if self.frames[0] == "no_rewards":
            im = sample("goal_quests").copy()
            im[370:430, 930:1080] = 0
            return im
        return sample(self.frames[0])

    def tap(self, x, y, delay, label):
        self.actions.append(label)
        self.frames.pop(0)

    def log(self, *args):
        pass

    def sleep(self, *args):
        pass


class TestSupportAuto(unittest.TestCase):
    def test_quests_then_mail(self):
        bot = Fake("city6", "daily6", "glow6", "chestwin6", "goal_quests",
                   "no_rewards", "city6", "report6", "s11_mail",
                   "s12_mail_after_claim", "s11_mail", "city_idle")
        self.assertEqual(sa.run(bot, "game"), "city")
        self.assertIn("accept_mail_reward", bot.actions)
        self.assertIn("daily_chest", bot.actions)

    def test_invitation(self):
        self.assertEqual(sa._invite(sample("invite6")), ("dismiss_invitation", 873, 131))
        self.assertFalse(sa._city(sample("invite6")))
        self.assertIsNone(sa._invite(sample("city6")))

    def test_unsupported(self):
        bot = Fake("hero_exp")
        self.assertEqual(sa.run(bot, "game"), "check screen")
        self.assertFalse(bot.actions)

    def test_help(self):
        def item(text, y):
            return OCRItem(text, normalize_text(text), .96, 640, y, 595, y-10, 90, 20)

        rows = [item("Trợ giúp liên minh", 82), item("Yêu cầu trợ giúp", 230),
                item("Giúp đỡ tất cả", 580)]
        im = sample("daily6").copy()
        im[568:592, 594:686] = (220, 160, 15)
        with patch.object(sa, "read_text", return_value=rows):
            self.assertEqual(sa._help(im), ("help_all", 640, 580))
            rows.append(item("Mua", 220))
            self.assertIsNone(sa._help(im))

    def test_events(self):
        bot = Fake("novice6", "explorer6", "claimed6", "start6", "startwin6",
                   "start6", "city_idle")
        sa.notices.run(bot, "game")
        self.assertTrue(sa._return(bot, "game"))
        self.assertEqual(bot.actions, ["event_reward", "free_track", "new_start",
                                       "hall_rewards", "confirm_rewards", "leave_event"])
        self.assertFalse(sa._city(sample("alliance_center6")))
