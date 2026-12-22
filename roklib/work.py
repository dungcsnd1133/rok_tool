"""Bounded city operations. The recurring worker collects visible resources only."""
from functools import lru_cache
import time
import cv2
from . import commander, construction
from .city import ROOT
from .adb import ADBError
from .ocr import read_text

@lru_cache(None)
def reference():
    img = cv2.imread(str(ROOT / "shots" / "harvest_idle.png"))
    if img is None:
        raise RuntimeError("Missing harvest_idle.png")
    return img


def city_visible(img):
    ref = reference()
    if (construction._unique(img, "build_clear", 593, 146, 657, 178) is not None
            or construction._unique(img, "mill_selected", 605, 472, 675, 548) is not None):
        return False
    # Downsampling SDK frames softens the menu icon under its unread badge.
    def delta(x,y):
        return cv2.absdiff(img[y-17:y+17,x-20:x+20],ref[y-17:y+17,x-20:x+20]).mean()
    hammer,menu=delta(59,540),delta(1230,669)
    if hammer>7 or menu>(9 if hammer<=3.5 else 7):
        return False
    return True


def scan(img, *, checked=False):
    if not checked and not city_visible(img):
        return [], False
    ref = reference()
    result = []
    for name,x,y in [("food",253,466),("wood",492,495),("stone",146,540),("builder",495,270)]:
        w,h = (48,12) if name=="builder" else (20,20)
        tpl = ref[y-h:y+h,x-w:x+w]
        scores = cv2.matchTemplate(img,tpl,cv2.TM_CCOEFF_NORMED)
        for _ in range(12):
            _,peak,_,(a,b)=cv2.minMaxLoc(scores)
            if peak < .91:
                break
            scores[max(0,b-40):b+41,max(0,a-40):a+41]=0
            if cv2.absdiff(img[b:b+2*h,a:a+2*w],tpl).mean()>15:
                continue
            if name=="builder":
                return result, True
            if 95 < a+w < 1180 and 75 < b+h < 615:
                result.append((name,a+w,b+h))
    return result, False


def capture(bot,package):
    if bot.stop_requested() or package+"/" not in bot.device.foreground():
        return None
    frame = bot.device.screenshot()
    h,w = frame.shape[:2]
    if w*9 != h*16:
        return None
    return cv2.resize(frame,(1280,720)),w,h


def act(bot, task, package, mode):
    resource = task.removeprefix("harvest-") if task.startswith("harvest-") else None
    if resource:
        if resource not in ("food","wood","stone"):
            raise ValueError("Unknown resource")
        task = "harvest"
    seen = set()
    previous = None
    for stage in range(13 if task=="harvest" else 3):
        def plan(img):
            if task=="hero":
                return commander.decide(img,stage)
            if task=="build-mill":
                step = construction.decide(img,"mill",selected_target="mill" if stage==2 else None)
                if step and step[0]==("build_open","build_select","build_confirm")[stage]:
                    return step
                return None
            return None

        frame = capture(bot,package)
        if frame is None:
            return "stopped"
        img,w,h = frame
        if task=="harvest":
            if not city_visible(img):
                bot.log("Không thấy thành phố. Kiểm tra menu hoặc bảng đang mở.")
                return "unknown"
            hits,free = scan(img,checked=True)
            if previous:
                n,a,b = previous
                if any(n==kind and abs(a-u)<16 and abs(b-v)<16 for kind,u,v in hits):
                    bot.log("Biểu tượng %s vẫn còn tại (%d,%d). Dừng để tránh bấm lặp.",n,a,b)
                    return "repeated screen"
                bot.log("Đã thấy %d biểu tượng biến mất sau khi chạm.",len(seen))
            if stage==12:
                return "limit"
            bot.log("Lương thực %d · Gỗ %d · Đá %d",*(sum(n==kind for n,_,_ in hits)
                    for kind in ("food","wood","stone")))
            decision = next((item for item in hits if not resource or item[0]==resource),None)
        else:
            decision = plan(img)
        if task=="build-mill" and stage==2 and not decision and mode!="preview":
            bot.sleep(.8)
            retry=capture(bot,package)
            if not retry or retry[1:]!=(w,h):
                return "screen changed"
            decision=plan(retry[0])
        if not decision:
            return "idle" if task=="harvest" else "unknown"
        bot.log("task=%s action=%s",task,decision)
        final = task=="harvest" or stage==2
        if mode=="preview" or (final and mode!="execute"):
            return "ready"
        name,x,y = decision
        if any(n==name and abs(x-a)<16 and abs(y-b)<16 for n,a,b in seen):
            return "repeated screen"
        check = capture(bot,package)
        if not check or check[1:]!=(w,h):
            return "screen changed"
        if task=="harvest":
            stable = decision in scan(check[0])[0]
        else:
            stable = plan(check[0])==decision
        if not stable or bot.stop_requested() or package+"/" not in bot.device.foreground():
            return "screen changed"
        seen.add(decision)
        previous = decision
        bot.tap(round(x*w/1280),round(y*h/720),1.6,name)
        if final and task!="harvest":
            return "tap unverified"
    return "limit"


def worker(bot,package,mode,seconds,interval):
    deadline = time.monotonic()+seconds
    failures = 0
    while time.monotonic()<deadline and not bot.stop_requested():
        try:
            result = act(bot,"harvest",package,mode)
            bot.log("harvest=%s",result)
            if result not in ("idle","ready","limit"):
                return result
            failures = 0
        except ADBError as exc:
            failures += 1
            bot.log("ADB %s",exc)
            if failures>=3:
                raise
        pause = max(0,min(interval,deadline-time.monotonic()))
        bot.log("Chờ %.0f giây. Còn %.0f giây trong phiên.",pause,max(0,deadline-time.monotonic()))
        bot.sleep(pause)
    return "finished"


def inspect_panel(img):
    from . import world,support
    from .city import PLANS
    items = read_text(img)
    hits,free = scan(img)
    print("Resources", hits, "Builder hint", free)
    for module in (world,support):
        step = module.decide(items)
        if step:
            print("Preview",step)
    for key,plan in PLANS.items():
        action = plan([i.text for i in items])
        if action:
            print("Preview",key,action)
    print("OCR", [i.text for i in items if i.score>=.6])
