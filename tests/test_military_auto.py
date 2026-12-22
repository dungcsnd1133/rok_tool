import unittest
from unittest.mock import Mock, patch

from roklib.auto import sample
from roklib.military_auto import run, _home, _training, _train


class MilitaryTests(unittest.TestCase):
    def setUp(self):
        self.bot = Mock(dry_run=False)
        self.bot.stop_requested.return_value = False
        self.bot.device.foreground.return_value = "game/window"
        self.bot.device.screenshot.return_value = sample("city_idle")

    def test_batch(self):
        self.bot.device.screenshot.side_effect = (
            [sample("city_idle")]*3 + [sample("barracks_selected")]*2 +
            [sample("infantry_panel")]*3)
        self.assertEqual(_train(self.bot, "game"), "training requested")
        self.bot.tap.assert_called_with(984, 577, 1.6, "train_20_infantry")
        img = sample("infantry_panel").copy()
        changed=img.copy()
        changed[410:431,1015:1032]=255
        self.assertIsNone(_training(changed))
        img[560:622,890:1079] = 0
        self.assertIsNone(_training(img))

    def test_home_buttons(self):
        for key in ("now", "s28_after_bot_run1", "s07_after_afk_claim"):
            self.assertEqual(_home(sample(key))[0], key)
        self.assertIsNone(_home(sample("s02_after_close")))

    def test_guards(self):
        self.bot.dry_run = True
        self.assertEqual(run(self.bot, "game"), "preview")
        self.bot.dry_run = False
        self.bot.device.foreground.return_value = "other/window"
        self.assertEqual(run(self.bot, "game"), "stopped")
        self.bot.tap.assert_not_called()

    def test_pass(self):
        self.bot.device.screenshot.side_effect = [
            sample("city_idle")]*2 + [sample("now")]*4 + [
            sample("s07_after_afk_claim")]*3 + [sample("city_idle")]
        with patch("roklib.skills.run",return_value="city"), patch("roklib.military_auto._train", return_value="skip"), \
             patch("roklib.military_auto.act", return_value="unknown") as hero, \
             patch("roklib.military_auto.campaign", return_value="completed") as fight:
            self.assertEqual(run(self.bot, "game"), "completed")
            hero.assert_not_called()
            fight.assert_called_once_with(self.bot, "game", 1, True, timeout=180)
            self.assertEqual(self.bot.tap.call_count, 2)
