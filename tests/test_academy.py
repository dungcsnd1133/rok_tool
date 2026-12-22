import unittest
from unittest.mock import Mock

from roklib import academy as a
from roklib.auto import sample


class AcademyTests(unittest.TestCase):
    def test_research(self):
        bot = Mock(dry_run=False)
        bot.device.foreground.return_value = "game/activity"
        bot.stop_requested.return_value = False
        frames = iter(["science6", "research6", "saw6", "city_idle"])
        bot.device.screenshot.return_value = sample(next(frames))
        def advance(*args):
            bot.device.screenshot.return_value = sample(next(frames))
        bot.tap.side_effect = advance
        self.assertEqual(a.run(bot, "game"), "research tapped")
        self.assertEqual([c.args[:2] for c in bot.tap.call_args_list],
                         [(1151, 305), (524, 469), (982, 522)])

    def test_guard(self):
        for k in ("alliance_center6", "hero_exp", "invite6", "city6"):
            self.assertIsNone(a.academy(sample(k)))
        for x, y in ((770, 422), (969, 422), (970, 520), (762, 196), (930, 548)):
            im = sample("saw6").copy()
            im[y-8:y+8, x-10:x+10] = (0, 0, 255)
            self.assertIsNone(a.academy(im))

    def test_duplicate_bubble(self):
        im = sample("science6").copy()
        im[300:341, 525:578] = im[285:326, 1125:1178]
        self.assertIsNone(a.academy(im))

    def test_switches_from_a_different_research_tab(self):
        im = sample("research6").copy()
        # A different selected tab changes its title and tab artwork while the
        # shared research window chrome remains the same.
        im[54:93, 485:795] = 0
        im[151:212, 35:105] = 0
        self.assertFalse(a._tree(im))
        self.assertEqual(a._economy_tab(im), ("economy_research_tab", 76, 180))

    def test_run_switches_from_military_tree_before_researching(self):
        bot = Mock(dry_run=False)
        bot.device.foreground.return_value = "game/activity"
        bot.stop_requested.return_value = False
        military = sample("research6").copy()
        military[54:93, 485:795] = 0
        military[151:212, 35:105] = 0
        frames = iter([sample("science6"), military, sample("research6"),
                       sample("saw6"), sample("city_idle")])
        bot.device.screenshot.return_value = next(frames)

        def advance(*args):
            bot.device.screenshot.return_value = next(frames)

        bot.tap.side_effect = advance
        self.assertEqual(a.run(bot, "game"), "research tapped")
        self.assertEqual([c.args[:2] for c in bot.tap.call_args_list],
                         [(1151, 305), (76, 180), (524, 469), (982, 522)])
