import unittest
from pathlib import Path
from unittest.mock import patch

import cv2

from roklib.screen import classify, describe
from roklib.vision import TemplateMatcher

ROOT = Path(__file__).resolve().parents[1]


class FrameTests(unittest.TestCase):
    def test_single_search_per_template_and_fresh_buffer(self):
        matcher = TemplateMatcher(ROOT / "templates")
        img = cv2.imread(str(ROOT / "shots" / "now.png"))
        for classify_frame in (classify, describe):
            with patch.object(matcher, "_score_map", wraps=matcher._score_map) as search:
                screen = classify_frame(img, matcher)
                self.assertEqual(screen.state, "victory")
                self.assertEqual(search.call_count, len(screen.scores))
            self.assertAlmostEqual(screen.scores["state_defeat"],
                                   matcher.score(img, "state_defeat"), places=5)
        img.fill(0)
        self.assertEqual(describe(img, matcher).state, "unknown")
