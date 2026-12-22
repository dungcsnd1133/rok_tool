"""City tasks on Vietnamese 16:9 screens. Never press an instant button."""
from functools import lru_cache
from pathlib import Path
import re
import cv2
from .ocr import read_text
from .building import plan_building
from .training import plan_training, plan_research

ROOT = Path(__file__).resolve().parents[1]
# Rectangles in reference captures only. Taps follow the actual matched icon.
ICONS = {
    "hammer": ("city_idle", 27, 515, 89, 568),
    "mill": ("city_idle", 616, 298, 679, 354),
    "hall": ("city_idle", 287, 81, 388, 174),
    "infantry": ("city_idle", 842, 137, 906, 184),
    "mill_title": ("mill_selected", 564, 201, 716, 239),
    "hall_title": ("hall_selected", 362, 94, 540, 126),
    "barracks_title": ("barracks_selected", 817, 139, 969, 177),
    "train": ("barracks_selected", 986, 383, 1060, 458),
    "wall_title": ("wall_selected", 564, 154, 716, 193),
    "social_title": ("social_selected", 564, 201, 716, 239),
    "arrow": ("mill_selected", 605, 472, 675, 548),
}
PLANS = {"building": plan_building, "training": plan_training, "research": plan_research}


@lru_cache(None)
def icon(key):
    file, x, y, r, b = ICONS[key]
    img = cv2.imread(str(ROOT / "shots" / (file + ".png")), 0)
    if img is None:
        raise RuntimeError("Missing reference: " + file)
    return img[y:b, x:r].copy()


def navigate(img, task):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    def find(key):
        ref = icon(key)
        h, w = ref.shape
        scores = cv2.matchTemplate(gray, ref, cv2.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv2.minMaxLoc(scores)
        if score < 0.88:
            return None
        scores[max(0,y-h):y+h, max(0,x-w):x+w] = 0
        if scores.max() >= (0.93 if key == "arrow" else 0.85):
            return None
        return x+w//2, y+h//2

    if task in PLANS or not find("hammer"):
        return None
    arrow = find("arrow")
    if arrow:
        x, y = arrow
        blue, green, red = map(int, img[y,x])
        if task == "infantry" and find("barracks_title"):
            button = find("train")
            if button:
                return "open_training", *button
        if green > max(blue, red)+50 and task in ("mill", "hall", "barracks", "social", "wall") and find(task+"_title"):
            return "open_upgrade", *arrow
        return None
    if task in ("wall", "social"):
        return None
    target = find("infantry" if task == "barracks" else task)
    if target:
        if task == "infantry":
            # The Z glyph animates over the pale idle bubble.
            x, y = target
            bubble = img[y-48:y-22,x-19:x+19]
            if bubble.size == 0 or cv2.countNonZero(cv2.inRange(
                    bubble, (150,170,170), (255,255,255))) < 310:
                return None
        return "select_"+task, *target


DEPENDENCIES = {
    "hall": {"NHAMAYGO": "mill", "TUONGTHANH": "wall"},
    "wall": {"NHAKETGIAO": "social"},
}


def prerequisite(img, task, items, wall_first=False):
    candidates = {}
    for b in items:
        if b.norm != "DI" or b.score < .55 or not (680 < b.cx < 1050 and 550 < b.cy < 590):
            continue
        labels = [i.norm.replace(" ", "") for i in items if i.score >= .72
                  and abs(i.cx-b.cx) < 50 and 18 < i.cy-b.cy < 46]
        if len(labels) != 1:
            continue
        roi = img[b.cy-12:b.cy+12, b.cx-45:b.cx+45]
        if cv2.countNonZero(cv2.inRange(roi, (175,105,0), (255,255,125))) < 1000:
            continue
        for name, child in DEPENDENCIES.get(task, {}).items():
            if re.fullmatch(name+r"CAP(?:DO\d+)?", labels[0]):
                if child in candidates:
                    return None
                candidates[child] = ("follow", child, b.cx, b.cy)
    # Prioritize wood production when the hall has multiple prerequisites.
    order = list(DEPENDENCIES.get(task, {}).values())
    if wall_first:
        order.reverse()
    return next((candidates[t] for t in order
                 if t in candidates), None)


def panel(img, task, follow=False):
    items = read_text(img)
    texts = [i.text for i in items]
    if task in PLANS:
        proposal = PLANS[task](texts)
        return ("preview", proposal or "unknown")
    titles = [i.norm.replace(" ", "") for i in items
              if 50 < i.cy < 110 and 450 < i.cx < 830 and i.score >= .70]
    expected = {"mill": r"NANGNHAMAYGOLENCAP\d+", "hall": r"NANGTOATHICHINHLENCAP\d+",
                "wall": r"NANGTUONGTHANHLENCAP\d+", "social": r"NANGNHAKETGIAOLENCAP\d+",
                "barracks": r"NANGDOANHTRAILENCAP\d+", "infantry": "HUANLUYENBOBINH"}
    if len(titles) != 1 or not re.fullmatch(expected[task], titles[0]):
        return ("stop", "unknown panel")
    if follow and not any(re.search(r"XAC NHAN|CANH BAO|TANG TOC|MUA", i.norm) for i in items):
        step = prerequisite(img, task, items, follow == "grow-wall")
        if step:
            return step
    if any(i.norm == "DI" or re.search(r"THIEU|KHONG DU|XAC NHAN|CANH BAO|TANG TOC|MUA", i.norm)
           for i in items):
        return ("stop", "requirements", [i.norm for i in items if i.cy > 390])
    label = "HUAN LUYEN" if task == "infantry" else "NANG CAP"
    buttons = [i for i in items if i.norm.replace(" ","")==label.replace(" ","")]
    if not buttons and task=="mill" and titles[0]=="NANGNHAMAYGOLENCAP4":
        # Exact known ordinary upgrade label only. Still require the timer and cost below.
        from types import SimpleNamespace
        ref=cv2.imread(str(ROOT/"shots"/"mill_panel.png"))
        if ref is not None:
            template=ref[521:546,926:1048]
            scores=cv2.matchTemplate(img[510:551,900:1075],template,cv2.TM_CCOEFF_NORMED)
            _,score,_,(x,y)=cv2.minMaxLoc(scores)
            if score>=.96:
                buttons=[SimpleNamespace(cx=961+x,cy=524+y,score=score)]
    if len(buttons) != 1:
        return ("stop", "ambiguous button" if buttons else "missing button")
    b = buttons[0]
    if b.score < .75 or not (910 < b.cx < 1060 and 500 < b.cy < 600):
        return ("stop", "unsafe button")
    if not any(abs(i.cx-b.cx)<65 and 12<i.cy-b.cy<48 and i.score >= .60 and
               re.fullmatch(r"(\d{1,2} [0-5]\d [0-5]\d|(?:\d+ ?PHUT ?)?\d+ ?GIAY)", i.norm) for i in items):
        return ("stop", "timer missing")
    costs = [i for i in items if 660 < i.cx < 1090 and b.cy-125 < i.cy < b.cy-70
             and re.fullmatch(r"\d+(?: \d+)?[KM]?", i.norm)]
    if not costs:
        return ("stop", "cost missing")
    for item in costs:
        pixels = img[item.y:item.y+item.h, item.x:item.x+item.w]
        if cv2.countNonZero(cv2.inRange(pixels, (0,0,155), (160,160,255))) > 8:
            return ("stop", "red cost")
    roi = img[b.cy-12:b.cy+15,b.cx-80:b.cx+80]
    blue = cv2.inRange(roi, (175, 105, 0), (255, 255, 125))
    if cv2.countNonZero(blue) < blue.size * .42:
        return ("stop", "not blue")
    if task=="mill" and abs(b.cx-987)<=4 and abs(b.cy-535)<=4:
        return ("ready",titles[0],987,535)
    return ("ready", titles[0], b.cx, b.cy)


def outcome(bot, package, task, title):
    if bot.stop_requested() or package + "/" not in bot.device.foreground():
        return "tap unverified"
    img = bot.device.screenshot()
    lines = {i.norm.replace(" ", "") for i in read_text(img) if i.score >= .75}
    if any(t in lines for t in ("XACNHAN", "CANHBAO", "KHONGDU", "MUA")):
        return "confirmation pending"
    if title in lines:
        return "tap unverified"
    if task == "infantry":
        if "DANGHUANLUYEN" in lines and "BOBINH" in lines:
            return "training observed"
    else:
        name, level = title[4:].split("LENCAP")
        if name in lines and "CAPDO"+level in lines:
            return "upgrade observed"
    return "tap unverified"


def run_city(bot, task, package, mode):
    follow = task if task in ("grow", "grow-wall") else False
    if follow:
        task = "hall"
    seen = set()
    retried = False
    for _ in range(8):
        if bot.stop_requested() or package + "/" not in bot.device.foreground():
            return "stopped"
        frame = bot.device.screenshot()
        h, w = frame.shape[:2]
        if w*9 != h*16:
            return "unsupported aspect ratio"
        img = cv2.resize(frame, (1280, 720))
        move = navigate(img, task)
        decision = move or panel(img, task, follow)
        if decision[0] == "follow":
            move = decision
        print(decision)
        if decision == ("stop", "missing button") and not retried and mode != "preview":
            retried = True
            bot.sleep(0.7)
            continue
        if not move and decision[0] != "ready":
            return decision[0]
        if mode == "preview" or (not move and mode != "execute"):
            return decision[0]
        key = (task, decision[0])
        if key in seen:
            return "repeated screen"
        seen.add(key)
        if move:
            fresh = bot.device.screenshot()
            if fresh.shape != frame.shape:
                return "screen changed"
            check = cv2.resize(fresh, (1280, 720))
            again = panel(check, task, follow) if move[0] == "follow" else navigate(check, task)
            if not again or again[:-2] != move[:-2] or any(
                    abs(a-b) > 4 for a,b in zip(again[-2:], move[-2:])):
                return "screen changed"
        if not move:
            fresh = bot.device.screenshot()
            if fresh.shape != frame.shape or panel(cv2.resize(fresh, (1280,720)), task) != decision:
                return "screen changed"
            # Recheck the control area after OCR latency.
            latest = bot.device.screenshot()
            if latest.shape != frame.shape:
                return "screen changed"
            delta = cv2.absdiff(img, cv2.resize(latest, (1280,720)))
            if (delta[490:650,880:1100].mean() > 3 or delta[55:110,400:870].mean() > 3
                    or delta[395:500,650:1090].mean() > 3):
                return "screen changed"
        if package + "/" not in bot.device.foreground() or bot.stop_requested():
            return "stopped"
        x, y = decision[-2:]
        bot.tap(round(x*w/1280), round(y*h/720), 1.8, decision[0])
        if not move:
            return outcome(bot, package, task, decision[1])
        if move[0] == "follow":
            task = move[1]
    return "step limit"
