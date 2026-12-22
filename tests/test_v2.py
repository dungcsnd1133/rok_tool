"""Tests for v2: OCR text normalisation, semantic intents, VLM parsing, dHash cache, SmartAgent."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv2  # noqa: E402

from roklib.ocr import OCRItem, normalize_text  # noqa: E402
from roklib.semantic import pick_intent  # noqa: E402
from roklib.vlm import Action, DecisionCache, dhash, hamming, parse_action  # noqa: E402
from roklib.agent import SmartAgent  # noqa: E402
from roklib.vision import TemplateMatcher  # noqa: E402
from test_bot import FakeDevice, FastBot  # noqa: E402


def item(text, cx=100, cy=100, score=0.9):
    return OCRItem(text=text, norm=normalize_text(text), score=score,
                   cx=cx, cy=cy, x=cx - 30, y=cy - 10, w=60, h=20)


class V2Tests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("Nhận"), "NHAN")
        self.assertEqual(normalize_text("Đọc và nhận tất"), "DOC VA NHAN TAT")
        self.assertEqual(normalize_text("Continue!"), "CONTINUE")
        self.assertEqual(normalize_text("TIẾP TỤC"), "TIEP TUC")

    def test_pick_intent_priority(self):
        items = [item("BẮT ĐẦU", 640, 630), item("TIẾP TỤC", 560, 608),
                 item("TRANG CHÍNH", 310, 609)]
        got = pick_intent(items)
        self.assertIsNotNone(got)
        self.assertEqual(got[0], "continue")
        self.assertEqual((got[1].cx, got[1].cy), (560, 608))

    def test_pick_intent_none_on_low_score(self):
        self.assertIsNone(pick_intent([item("TIẾP TỤC", score=0.3)]))

    def test_parse_action_plain_and_fenced(self):
        a = parse_action('{"action":"tap","x":10,"y":20,"reason":"nut"}')
        self.assertEqual((a.action, a.x, a.y), ("tap", 10, 20))
        b = parse_action('```json\n{"action":"wait","ms":1500}\n```')
        self.assertEqual(b.action, "wait")
        c = parse_action("khong phai json")
        self.assertEqual(c.action, "wait")
        d = parse_action('{bad json}')
        self.assertEqual(d.action, "wait")

    def test_dhash_and_hamming(self):
        img = cv2.imread(str(ROOT / "shots" / "now.png"))
        self.assertEqual(hamming(dhash(img), dhash(img)), 0)
        other = cv2.imread(str(ROOT / "shots" / "s20_city_now.png"))
        self.assertGreater(hamming(dhash(img), dhash(other)), 6)

    def test_decision_cache_roundtrip(self):
        img = cv2.imread(str(ROOT / "shots" / "s23_after_quest_gift_click.png"))
        tmp = Path(tempfile.mkdtemp(prefix="rok_cache_")) / "cache.json"
        c = DecisionCache(tmp)
        self.assertIsNone(c.lookup(img, "goal A"))
        c.store(img, "goal A", Action("tap", 12, 34, reason="test"))
        got = c.lookup(img, "goal A")
        self.assertIsNotNone(got)
        self.assertEqual((got.action, got.x, got.y), ("tap", 12, 34))
        self.assertIsNone(c.lookup(img, "goal B"))
        # reload from disk
        c2 = DecisionCache(tmp)
        self.assertIsNotNone(c2.lookup(img, "goal A"))


class StubPlanner:
    def __init__(self):
        self.calls = 0

    def decide(self, img, goal, history=None, ocr_lines=None):
        self.calls += 1
        return Action("tap", 100, 100, reason="stub decision")


class SmartAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matcher = TemplateMatcher(ROOT / "templates", 0.85)

    def make_bot(self, frames):
        dev = FakeDevice(frames)
        tmp = Path(tempfile.mkdtemp(prefix="rok_v2_"))
        bot = FastBot(dev, self.matcher, root=tmp, poll=0.0)
        return bot, dev

    def test_vlm_fallback_on_unknown_then_template_again(self):
        bot, dev = self.make_bot(["s23_after_quest_gift_click.png",
                                  "s07_after_afk_claim.png"])
        planner = StubPlanner()
        cache = DecisionCache(Path(tempfile.mkdtemp()) / "cache.json")
        agent = SmartAgent(bot, planner, cache, goal="test", use_ocr=False)
        steps = agent.run(max_seconds=10.0, max_steps=3)
        self.assertEqual(planner.calls, 1)
        self.assertEqual(len(agent.actions), 1)
        self.assertEqual(agent.actions[0]["action"], "tap")
        # after the smart tap, template path handled campaign state
        self.assertTrue(any(s.action == "campaign_start" for s in steps))
        self.assertEqual(dev.taps[0], (100, 100))

    def test_cache_avoids_second_vlm_call(self):
        frames = ["s23_after_quest_gift_click.png"]
        cachepath = Path(tempfile.mkdtemp()) / "cache.json"
        bot1, _ = self.make_bot(frames)
        p = StubPlanner()
        a1 = SmartAgent(bot1, p, DecisionCache(cachepath), goal="g", use_ocr=False)
        a1.run(max_seconds=10.0, max_steps=1)
        self.assertEqual(p.calls, 1)

        bot2, _ = self.make_bot(frames)
        p2 = StubPlanner()
        a2 = SmartAgent(bot2, p2, DecisionCache(cachepath), goal="g", use_ocr=False)
        a2.run(max_seconds=10.0, max_steps=1)
        self.assertEqual(p2.calls, 0)
        self.assertEqual(a2.actions[0]["action"], "tap")

    def test_without_planner_and_ocr_just_waits(self):
        bot, dev = self.make_bot(["s23_after_quest_gift_click.png"])
        agent = SmartAgent(bot, None, None, use_ocr=False)
        agent.run(max_seconds=0.15, max_steps=1)
        self.assertEqual(agent.actions, [])
        self.assertEqual(dev.taps, [])


if __name__ == "__main__":
    unittest.main()
