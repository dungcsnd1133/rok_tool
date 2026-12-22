"""Construction planner for normalized 1280x720 BGR frames."""
from functools import lru_cache
from pathlib import Path

import cv2

from .ocr import normalize_text

SHOTS = Path(__file__).resolve().parents[1] / "shots"


@lru_cache(None)
def _sample(name, x, y, right, bottom):
    frame = cv2.imread(str(SHOTS / (name + ".png")))
    if frame is None:
        return None
    return frame[y:bottom, x:right].copy()


def _same(frame, name, x, y, right, bottom, tolerance=10):
    ref = _sample(name, x, y, right, bottom)
    if ref is None:
        return False
    return cv2.absdiff(frame[y:bottom, x:right], ref).mean() <= tolerance

def _unique(img, name, x, y, right, bottom):
    ref = _sample(name, x, y, right, bottom)
    if ref is None:
        return None
    scores = cv2.matchTemplate(img, ref, cv2.TM_CCOEFF_NORMED)
    _, peak, _, (a, b) = cv2.minMaxLoc(scores)
    if peak < .94:
        return None
    scores[max(0,b-20):b+21, max(0,a-20):a+21] = 0
    if scores.max() >= .88:
        return None
    return a - x, b - y


def cancel_target(img):
    """Recognize the placement controls without authorizing construction."""
    shift = _unique(img, "build_clear", 590, 111, 660, 177)
    if shift is None:
        return None
    dx,dy = shift
    if not (0 <= 590+dx and 816+dx <= 1280 and 111+dy >= 0 and 355+dy <= 720):
        return None
    for x,y,r,b in ((590,111,660,177),(730,112,815,175)):
        ref = _sample("build_clear",x,y,r,b)
        if cv2.absdiff(img[y+dy:b+dy,x+dx:r+dx],ref).mean()>12:
            return None
    return "cancel_placement",625+dx,144+dy


def decide(img, target, *, selected_target=None):
    """Supply selected_target only immediately after executing build_select."""
    supported = {"NHA MAY GO", "MILL"}
    if img.shape != (720, 1280, 3) or normalize_text(target) not in supported:
        return None
    if selected_target is not None:
        if normalize_text(selected_target) not in supported:
            return None
        shift = _unique(img, "build_clear", 730, 112, 815, 175)
        if shift is None:
            return None
        dx, dy = shift
        if not (0 <= 572+dx and 830+dx <= 1280 and 90+dy >= 0 and 372+dy <= 720):
            return None
        # Check both controls, the mill preview, placement brackets and free footprint.
        for x, y, r, b in ((590, 111, 660, 177), (730, 112, 815, 175),
                           (641, 242, 742, 330), (625, 252, 652, 274),
                           (740, 333, 767, 355)):
            ref = _sample("build_clear", x, y, r, b)
            crop=img[y+dy:b+dy, x+dx:r+dx]
            if cv2.absdiff(crop, ref).mean() > (18 if x==641 else 12):
                if y<200:
                    return None
                # The same preview can overlap trees or an existing farm.
                alt=_sample("build_offset",x-55,y+2,r-55,b+2)
                if alt is None or cv2.absdiff(crop,alt).mean()>12:
                    return None
        ground = img[304+dy:371+dy, 630+dx:790+dx]
        if cv2.countNonZero(cv2.inRange(ground, (0,150,0), (80,255,140))) < 1800:
            return None
        if cv2.countNonZero(cv2.inRange(ground, (0,0,175), (90,90,255))) > 50:
            return None
        return "build_confirm", 774+dx, 144+dy

    # Only the unlocked mill with the captured 100 food, 1s and 1/2 offer.
    if _same(img, "build_menu", 22, 368, 94, 454):
        for box in ((196,512,340,545), (218,590,293,636), (139,664,200,693),
                    (350,665,390,693), (188,365,340,445)):
            if not _same(img, "build_menu", *box, tolerance=3):
                return None
        return "build_select", 265, 414

    if (_same(img, "city_idle", 35, 518, 82, 563)
            and _same(img, "city_idle", 1209, 651, 1254, 686)
            and _same(img, "city_idle", 19, 12, 76, 74)
            and _unique(img, "build_clear", 593, 146, 657, 178) is None
            and _unique(img, "mill_selected", 605, 472, 675, 548) is None):
        return "build_open", 58, 540
    return None
