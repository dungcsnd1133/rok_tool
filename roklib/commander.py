"""Recognize only the three verified commander screens at 1280x720."""
from functools import lru_cache
from pathlib import Path

import cv2

SHOTS = Path(__file__).resolve().parents[1] / "shots"


@lru_cache(None)
def _reference(name):
    return cv2.imread(str(SHOTS / (name + ".png")))


def _matches(img, name, boxes):
    ref = _reference(name)
    if ref is None or ref.shape != img.shape:
        return False
    for x, y, r, b in boxes:
        # Require matching colors too: darkened panels underneath dialogs fail.
        delta = cv2.absdiff(img[y:b, x:r], ref[y:b, x:r])
        if delta.mean() > (15 if name == "city_idle" and y == 696 else 9):
            return False
    return True


def decide(img, stage):
    """Return one action for the expected stage only, never loop on item use."""
    if img is None or img.shape != (720, 1280, 3):
        return None
    if stage == 0 and _matches(img, "city_idle", [
            (28, 521, 84, 566), (1005, 653, 1053, 692), (997, 696, 1063, 715)]):
        return "open_commander", 1030, 670
    if stage == 1 and _matches(img, "hero_panel", [
            (861, 107, 990, 140), (880, 275, 921, 307), (1189, 277, 1237, 312)]):
        return "open_exp", 1215, 292
    if stage == 2 and _matches(img, "hero_exp", [
            (521, 70, 759, 102), (319, 126, 376, 178),  # Tôn Tử portrait
            (221, 380, 304, 461), (331, 379, 576, 404),  # 100 XP, level 1
            (332, 443, 419, 461), (889, 395, 1067, 447)]):
        return "use_common_exp", 978, 421
    return None

