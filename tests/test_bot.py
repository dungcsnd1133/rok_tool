"""Offline tests for the robot toolkit (no emulator needed).

Run:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from roklib.bot import Bot, BotStopped  # noqa: E402
from roklib.screen import (BUTTON_CHECKS, CLOSE_CHECKS, STATE_CHECKS,  # noqa: E402
                           describe)
from roklib.vision import TemplateMatcher  # noqa: E402

SHOTS = ROOT / "shots"

# screenshot -> expected (state, detail-or-None)
EXPECTED = {
    "now.png": ("victory", None),
    "s01_after_continue.png": ("offer", None),
    "s02_after_close.png": ("formation", None),
    "s04_backkey.png": ("warning", None),
    "s05_after_confirm_exit.png": ("campaign", "claimable"),
    "s06_after_claim.png": ("afk_reward", None),
    "s07_after_afk_claim.png": ("campaign", "startable"),
    "s08_city.png": ("profile", None),
    "s09_cityview.png": ("city", None),
    "s10_menu.png": ("city_menu", None),
    "s11_mail.png": ("mail", None),
    "s12_mail_after_claim.png": ("popup_confirm", None),
    "s13_mail_after_confirm.png": ("popup", "close_popup_light"),
    "s16_city.png": ("notice", None),
    "s20_city_now.png": ("city_menu", None),
    "s21_after_bubble_click.png": ("placement", None),
    "s24_back_from_commander.png": ("exit_confirm", None),
    "s26_advisor.png": ("advisor", None),
    "s28_after_bot_run1.png": ("defeat", None),
    "s29_formation_now.png": ("formation", None),
}


class FakeDevice:
    """Plays back a list of frames; records taps/keys."""

    def __init__(self, frames: list[str], loop_last: bool = True):
        self.frames = [cv2.imread(str(SHOTS / name)) for name in frames]
        self.loop_last = loop_last
        self.i = 0
        self.taps: list[tuple[int, int]] = []
        self.keys: list[int] = []

    def screenshot(self):
        if self.i < len(self.frames):
            img = self.frames[self.i]
        else:
            img = self.frames[-1]
        if self.loop_last and self.i < len(self.frames) - 1:
            self.i += 1
        return img

    def tap(self, x, y):
        self.taps.append((int(x), int(y)))

    def back(self):
        self.keys.append(4)


class FastBot(Bot):
    def sleep(self, seconds):  # no waiting in tests
        if self.stop_requested():
            raise BotStopped("STOP")


class ClassificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matcher = TemplateMatcher(ROOT / "templates", 0.85)

    def test_all_referenced_templates_exist(self):
        referenced = set()
        for _, tpl, _ in STATE_CHECKS + BUTTON_CHECKS + CLOSE_CHECKS:
            referenced.add(tpl)
        for name in referenced:
            self.assertTrue((ROOT / "templates" / f"{name}.png").exists(), name)

    def test_known_screens(self):
        for shot, (state, detail) in EXPECTED.items():
            path = SHOTS / shot
            if not path.exists():
                self.skipTest(f"thieu anh mau {shot}")
                continue
            img = cv2.imread(str(path))
            scr = describe(img, self.matcher)
            self.assertEqual(scr.state, state, f"{shot}: got {scr.state} ({scr.detail})")
            if detail is not None:
                self.assertEqual(scr.detail, detail, shot)

    def test_annotation_keeps_shape(self):
        from roklib.vision import annotate
        img = cv2.imread(str(SHOTS / "now.png"))
        s = describe(img, self.matcher)
        out = annotate(img, list(s.matches.values()))
        self.assertEqual(out.shape, img.shape)


class BotFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matcher = TemplateMatcher(ROOT / "templates", 0.85)

    def make_bot(self, frame_names, dry_run=False, tmp=None):
        dev = FakeDevice(frame_names)
        bot = FastBot(dev, self.matcher, root=Path(tempfile.mkdtemp(prefix="rok_test_")),
                      dry_run=dry_run, poll=0.0)
        bot.logger.addHandler(__import__("logging").NullHandler())
        bot.unknown_shot_dir = Path(tempfile.mkdtemp(prefix="rok_unknown_"))
        return bot, dev

    def test_victory_then_formation_taps_right_buttons(self):
        bot, dev = self.make_bot(["now.png", "s02_after_close.png", "s02_after_close.png"])
        steps = bot.run(max_seconds=60.0, max_steps=2)
        self.assertEqual([s.action for s in steps], ["victory_continue", "formation_start"])
        # after action 1 the screenshot index moved to formation frame
        self.assertEqual(dev.taps[0], (568, 605))
        self.assertEqual(dev.taps[1], (742, 636))

    def test_campaign_claim_popup_flow(self):
        bot, dev = self.make_bot([
            "s05_after_confirm_exit.png",  # campaign claimable
            "s06_after_claim.png",         # afk_reward popup after NHAN
            "s07_after_afk_claim.png",     # campaign startable
        ])
        steps = bot.run(max_seconds=60.0, max_steps=3)
        self.assertEqual([s.action for s in steps],
                         ["campaign_claim", "afk_claim", "campaign_start"])
        self.assertEqual(dev.taps[0], (1190, 432))
        self.assertEqual(dev.taps[1], (641, 585))
        self.assertEqual(dev.taps[2], (640, 630))

    def test_mail_open_and_claim(self):
        bot, dev = self.make_bot(["s20_city_now.png", "s11_mail.png"])
        steps = bot.run(max_seconds=60.0, max_steps=2)
        self.assertEqual([s.action for s in steps], ["menu_mail", "mail_claim_all"])

    def test_warning_confirm_and_exit_cancel(self):
        bot, dev = self.make_bot(["s24_back_from_commander.png", "s04_backkey.png"])
        steps = bot.run(max_seconds=60.0, max_steps=2)
        self.assertEqual([s.action for s in steps], ["exit_cancel", "warning_confirm"])
        self.assertEqual(dev.taps[0], (771, 474))  # HUY
        self.assertEqual(dev.taps[1], (478, 513))  # CO

    def test_popup_light_close(self):
        bot, dev = self.make_bot(["s13_mail_after_confirm.png"])
        steps = bot.run(max_seconds=1.0, max_steps=1)
        self.assertEqual(steps[0].action, "popup_close")

    def test_dry_run_never_taps(self):
        bot, dev = self.make_bot(["now.png", "s20_city_now.png"], dry_run=True)
        bot.run(max_seconds=60.0, max_steps=2)
        self.assertEqual(dev.taps, [])
        self.assertEqual(dev.keys, [])

    def test_stop_file_stops_bot(self):
        bot, dev = self.make_bot(["now.png"])
        bot.stop_file.write_text("stop", encoding="utf-8")
        with self.assertRaises(BotStopped):
            bot.run(max_seconds=1.0, max_steps=1)
        self.assertEqual(dev.taps, [])

    def test_consecutive_defeats_stops_bot(self):
        defeat = "s28_after_bot_run1.png"
        bot, dev = self.make_bot([defeat, "s02_after_close.png", defeat,
                                  "s02_after_close.png", defeat])
        bot.max_consecutive_defeats = 3
        with self.assertRaises(BotStopped) as ctx:
            bot.run(max_seconds=60.0, max_steps=5)
        self.assertIn("thua 3 tran", str(ctx.exception))
        # 2 lan thua dau bam TRANG CHINH, lan thu 3 dung truoc khi bam.
        self.assertEqual(dev.taps, [(310, 636), (742, 636)] * 2)

    def test_repeated_results_count_once(self):
        for frame, counts in [("now.png", (1, 0)), ("s28_after_bot_run1.png", (0, 1))]:
            bot, dev = self.make_bot([frame])
            img, screen = bot.capture()
            for _ in range(3):
                bot.step(img, screen)
            self.assertEqual((bot.wins, bot.defeats), counts)
            self.assertEqual(len(dev.taps), 1)

    def test_formation_missing_button(self):
        bot, dev = self.make_bot(["s02_after_close.png"])
        img, screen = bot.capture()
        bot._find = lambda *args: None
        self.assertEqual(bot.step(img, screen).action, "no_action")
        self.assertEqual(dev.taps, [])

    def test_mail_cooldown_after_popup(self):
        bot, dev = self.make_bot(["s11_mail.png", "s12_mail_after_claim.png",
                                  "s13_mail_after_confirm.png", "s20_city_now.png"])
        steps = bot.run(max_seconds=60, max_steps=4)
        self.assertEqual(steps[-1].action, "mail_cooldown")
        self.assertEqual(len(dev.taps), 3)

    def test_mail_cooldown_prevents_reopen(self):
        import time
        bot, dev = self.make_bot(["s20_city_now.png"])
        bot.last_mail_close = time.time()
        steps = bot.run(max_seconds=1.0, max_steps=1)
        self.assertEqual(steps[0].action, "mail_cooldown")
        self.assertEqual(dev.taps, [])

    def test_unknown_screen_waits_instead_of_back(self):
        bot, dev = self.make_bot(["s23_after_quest_gift_click.png"])
        bot.unknown_patience = 0.0
        bot.run(max_seconds=0.15, max_steps=1)
        self.assertEqual(dev.keys, [])  # no BACK spam during battle/animation


if __name__ == "__main__":
    unittest.main()
