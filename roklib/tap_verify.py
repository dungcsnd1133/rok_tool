"""Machine 1 fallback for taps without an explicit outcome detector."""
from time import monotonic
import cv2
import numpy as np


def patch(image, target):
    _,x,y=target
    return image[max(0,y-42):y+43,max(0,x-75):x+76]


def changed(before, after, threshold):
    delta=cv2.absdiff(before,after)
    return np.mean(delta.max(axis=2)>32)>=threshold


def transition(before, after, target, identify):
    # A black loading frame, background animation or OCR miss alone proves nothing.
    if np.std(cv2.resize(after,(80,45)))<5:
        return False
    name,x,y=target
    # The construction timer remains visible while the radial menu opens.
    # Deselect taps empty grass, so only the radial buttons change.
    if name=="commander":
        # Portraits remain present after selection. Require the gold halo
        # outside the portrait and the commander detail panel.
        from .roster import page
        edge=after[y-22:y+24,x+46:x+56]
        return (page(after) and bool(identify(after)) and
                cv2.countNonZero(cv2.inRange(edge,(0,160,200),(165,255,255)))>130)
    if name=="select_construction":
        from .speedups import arrow
        return bool(arrow(after)) and not arrow(before)
    if name=="deselect":
        from .speedups import arrow
        from .hall_goal import green
        from .work import city_visible
        return city_visible(after) and not (green(after) or arrow(after))
    if name in ("advisor_story_next","star_tutorial_next"):
        return changed(before[555:660,220:950],after[555:660,220:950],.008)
    if not changed(patch(before,target),patch(after,target),.08):
        return False
    current=identify(after)
    return not current or current[0]!=name or abs(current[1]-x)+abs(current[2]-y)>24


def blocked(bot,target,image):
    now=monotonic()
    entries=vars(bot).get("_tap_failures",{})
    bot._tap_failures={k:v for k,v in entries.items() if v[0]>now}
    for (name,x,y),(_,old) in bot._tap_failures.items():
        if name==target[0] and abs(target[1]-x)+abs(target[2]-y)<=16:
            if not changed(old,patch(image,(name,x,y)),.15):
                return True
    return False


def failed(bot,target,before,after):
    from .recovery import review_error
    bot._tap_failures[tuple(target)]=(monotonic()+30,patch(before,target).copy())
    review_error(bot,"click unverified "+target[0],after)
