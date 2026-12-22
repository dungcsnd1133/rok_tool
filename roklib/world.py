"""Propose one world-map step from current OCR. Use bounded, double-checked map actions."""
import re

from .ocr import OCRItem


# Each proposal needs an independent title/target and a unique button.
_TITLES = {
    "scout": r"TRAI TRINH SAT|TRAM TRINH SAT|TRINH SAT VIEN|SUONG MU",
    "village": r"LANG BO LAC|NGOI LANG BO LAC",
    "cave": r"HANG DONG(?: BI AN)?|HANG BI AN",
    "barbarian": r"(?:QUAN |NGUOI |LINH )?DA MAN|BARBARIANS?",
    "gathering": r"MO (?:VANG|DA|GO)|RUONG LUA|NONG TRAI BO HOANG|DAT TRONG TROT|BAI GO|RUNG GO",
}
_MARCH = {
    "DAO QUAN MOI": "new_troop",
    "DOI QUAN MOI": "new_troop",
    "HANH QUAN": "dispatch_proposal",
    "XUAT QUAN": "dispatch_proposal",
}
_STEPS = {
    "scout": {"KHAM PHA": "explore", "TRINH SAT": "scout",
              "GUI TRINH SAT": "dispatch_proposal"},
    "village": {"THAM": "visit", "GHE THAM": "visit", "GHE": "visit",
                "NHAN": "claim"},
    "cave": {"KHAM PHA": "explore", "DIEU TRA": "investigate",
             "GUI TRINH SAT": "dispatch_proposal"},
    "barbarian": {"TIM KIEM": "search", "TAN CONG": "attack_proposal", **_MARCH},
    "gathering": {"TIM KIEM": "search", "THU THAP": "gather", **_MARCH},
}
_BLOCK = re.compile(
    r"\b(?:MUA|DA QUY|NGOC|GEMS?|TANG TOC|XAC NHAN|CANH BAO|KHONG DU|"
    r"KE DICH|DOI THU|NGUOI CHOI|CHIEM DONG|DA CHIEM|DA BI CHIEM|DANG BI CHIEM|THANH PHO|TAP KET|HUY HANH QUAN|"
    r"KHONG THE|DANG HANH QUAN|DA DAY|BO SUNG|NAP TIEN|HOI PHUC)\b"
)


def decide(items: list[OCRItem]) -> tuple[str, str, int, int] | None:
    """Return an advisory (category, step, x, y) or abstain on ambiguity."""
    if any(_BLOCK.search(it.norm) for it in items):
        return None
    targets = [
        category
        for it in items if it.score >= 0.80
        for category, pattern in _TITLES.items()
        if re.fullmatch(rf"(?:{pattern})(?: (?:CAP(?: DO)?|LV) ?[0-9]+)?", it.norm)
    ]
    if len(targets) != 1:
        return None
    category = targets[0]
    steps = _STEPS[category]
    choices = [it for it in items if it.norm in steps]
    if len(choices) != 1:
        return None
    button = choices[0]
    if not button.score >= 0.85 or button.cx < 0 or button.cy < 0:
        return None
    return category, steps[button.norm], button.cx, button.cy

def _target(im):
    import cv2
    from .ocr import read_text
    if im.shape[:2]!=(720,1280):
        return
    labels=read_text(im)
    result=decide(labels)
    if not result:
        return
    kind,action,x,y=result
    if not (105<x<1175 and 100<y<680):
        return
    if kind not in ("scout","cave","gathering","barbarian"):
        return
    if any(t.norm in ("TAN CONG","TAP KET") for t in labels) and kind!="barbarian":
        return
    if kind=="barbarian":
        if not any(re.fullmatch(r"(?:QUAN |NGUOI |LINH )?DA MAN CAP (?:DO )?[1-3]",t.norm)
                   and t.score>=.93 for t in labels):
            return
        if action!="search":
            # Require explicit idle troop and stamina before engaging a PvE target.
            if not any(t.norm=="DAO QUAN RANH" and t.score>=.9 for t in labels):
                return
            if not any(re.fullmatch(r"THE LUC [1-9][0-9]{2,3}(?: [0-9]{3,4})?",t.norm)
                       and t.score>=.9 for t in labels):
                return
    if kind=="gathering" and action!="search":
        return  # pilot2.resource_action owns the gathering march
    if cv2.countNonZero(cv2.inRange(im[y-18:y+18,x-68:x+68],(165,95,0),(255,255,130)))>1750:
        return "world_"+kind+"_"+action,x,y


def tick(bot,p,img):
    """Advance a visible target once, never loop on a stationary button."""
    from time import monotonic
    from .auto import checked_tap
    if bot.dry_run or bot.stop_requested() or p not in ("com.rok.gp.vn","com.lilithgame.roc.gp"):
        return False
    now=monotonic()
    if now<getattr(bot,"_map_scan_after",0):
        return False
    bot._map_scan_after=now+20
    target=_target(img)
    if not target or now<getattr(bot,"_map_retry",{}).get(target[0],0):
        return False
    if checked_tap(bot,p,lambda i:target if _target(i)==target else None):
        bot._map_retry={**getattr(bot,"_map_retry",{}),target[0]:monotonic()+90}
        bot._map_scan_after=0
        return True
    return False
