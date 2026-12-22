"""Opt-in for timed construction only. Never purchase, refill or confirm."""
from dataclasses import dataclass
import time
import cv2
import re
from .auto import checked_tap,frame,sample,same
from .ocr import read_text
from .work import city_visible

def timer(im):
    if not city_visible(im):
        return
    tpl=sample("mine_busy4")[389:414,572:597]
    scores=cv2.matchTemplate(im[120:590,140:1100],tpl,cv2.TM_CCOEFF_NORMED)
    _,peak,_,(x,y)=cv2.minMaxLoc(scores)
    if peak>.91:
        return "select_construction",x+184,y+64

def arrow(im):
    # The chat strip clips the lower half when the wall is near the bottom.
    ref=sample("wall_low")
    if (timer(im)==("select_construction",675,466)
            and cv2.absdiff(im[337:366,620:784],ref[337:366,620:784]).mean()<7
            and cv2.absdiff(im[592:634,659:742],ref[592:634,659:742]).mean()<8):
        return "open_speedups",700,617
    tpl=sample("speedmine")[606:639,386:458]
    score=cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED)
    _,peak,_,(x,y)=cv2.minMaxLoc(score)
    if peak>.94 and 155<x<1110 and 200<y<625 and cv2.absdiff(im[y:y+33,x:x+72],tpl).mean()<10:
        return "open_speedups",x+36,y+15

def close(im):
    if same(im,"speedlist",(562,65,708,100)) and same(im,"speedlist",(1074,62,1109,101)):
        return "close_speedups",1091,82

# The item list is sorted by category, then by duration. Coordinates are
# valid for one frame only: a depleted stack removes its entire row.
RESERVE = 12
MAX_USES = 36
MAX_SCROLLS = 14

@dataclass(frozen=True, order=True)
class Boost:
    universal: bool
    minutes: int

    def move(self, y):
        kind = "universal" if self.universal else "building"
        return f"{kind}_{self.minutes}", 956, y

    def label(self):
        category = "đa dụng" if self.universal else "xây dựng"
        duration = f"{self.minutes // 60} giờ" if self.minutes % 60 == 0 else f"{self.minutes} phút"
        return f"{category} {duration}"


def _clock_value(labels):
    if len(labels) == 1 and labels[0].score > .70 and re.fullmatch(
            r"\d{1,2} [0-5]\d [0-5]\d", labels[0].norm):
        h, m, s = map(int, labels[0].norm.split())
        return h * 3600 + m * 60 + s


def _clock(items):
    return _clock_value([i for i in items if 600 < i.cx < 710 and 130 < i.cy < 166])


def _quick_clock(im):
    """Recognize only a pair of tightly cropped clocks. Require agreement."""
    from .ocr import _engine
    reads,_=_engine().text_recognizer([im[138:158,619:694],im[136:161,618:695]])
    if len(reads)!=2 or reads[0][0]!=reads[1][0] or min(float(q) for _,q in reads)<.75:
        return None
    value=reads[0][0]
    if re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d",value):
        h,m,s=map(int,value.split(':'))
        return h*3600+m*60+s

def _clock_crop(im):
    value=_quick_clock(im)
    if value is not None:
        return value
    return _slow_clock(im)

def _visible_best(rows,left,shop):
    best=_best(rows,left)
    if not best:
        return None
    # In the last ten minutes, a verified 5-minute stack fits before a
    # 10-minute pack, and 1 minute fits below five. No need to hunt a store row.
    available=(left-RESERVE)//60
    if not best.universal and ((available<5 and best.minutes==1) or
            (5<=available<10 and best.minutes==5)):
        return best
    if shop and any(not b.universal for b in rows):
        return best
    return None

def _fast_page(im,left):
    """Only accept complete known rows with a visible Use button and stock."""
    from .ocr import _engine,normalize_text
    ref=sample("fast_boosts")
    if ref is None or not close(im):
        return
    def match(a,b,minimum=.975):
        return cv2.matchTemplate(a,b,cv2.TM_CCOEFF_NORMED)[0,0]>minimum
    shop=match(im[465:544,338:550],ref[465:544,338:550])
    if left>=612 and not shop:
        return
    candidates=[]
    for y in (254,380,506):
        if not _use_button(im,y):
            if shop and y==506:
                break
            return
        for boost,ry in ((Boost(False,1),100),(Boost(False,5),254),(Boost(True,480),380)):
            digit=415 if boost.universal else 540
            if (match(im[y-40:y-14,digit:digit+50],ref[ry-40:ry-14,digit:digit+50],.96) and
                match(im[y-41:y+15,226:310],ref[ry-41:ry+15,226:310],.95) and
                match(im[y-40:y-14,332:652],ref[ry-40:ry-14,332:652])):
                candidates.append((boost,y))
                break
        else:
            if left<612 and candidates:
                break
            return
    rows=dict(candidates)
    best=_visible_best(rows,left,shop)
    if not best:
        return
    y=rows[best]
    labels,_=_engine().text_recognizer([im[y+20:y+46,328:482]])
    if len(labels)!=1 or float(labels[0][1])<.65:
        return
    if not re.fullmatch(r"DA SO HUU [1-9]\d*",normalize_text(labels[0][0])):
        return
    return best,y

def _slow_clock(im):
    labels = read_text(cv2.resize(im[134:163,594:711], None, fx=4, fy=4))
    return _clock_value(labels)


def _owned(im, items, y):
    for a in items:
        if not (335 < a.cx < 495 and abs(a.cy - y - 33) < 10 and a.score > .57):
            continue
        count = re.fullmatch(r"DA S[O ]*H[A-Z ]* ([1-9]\d*|[1IL]+)", a.norm)
        if not count:
            continue
        if count[1].isdigit():
            return True
        # OCR can turn 11 into LL. Re-read the number, never assume ownership.
        for crop in (im[a.cy-15:a.cy+16,418:478], im[a.cy-13:a.cy+14,417:468]):
            digits = read_text(cv2.resize(crop, None, fx=4, fy=4))
            if len(digits) == 1 and digits[0].score > .60:
                return bool(re.fullmatch(r"[1-9]\d*", digits[0].norm))
        return False
    return False


def _use_button(im, y):
    button = sample("speedlist")[231:277,878:1034]
    area = im[y-28:y+28,872:1040]
    return (area[:,:,0].mean() > 175 and
            cv2.matchTemplate(area, button, cv2.TM_CCOEFF_NORMED).max() >= .96)


def _rows(im, items, *, research=False):
    rows = {}
    for i in items:
        if not (355 < i.cx < 575 and 202 <= i.cy <= 566 and i.score >= .75):
            continue
        match = re.fullmatch(r"TANGTOC(XAYDUNG|NGHIENCUU)?([1-9]\d?)(PHUT|GIO)", i.norm.replace(" ", ""))
        if not match:
            continue
        if match[1] and match[1]!=("NGHIENCUU" if research else "XAYDUNG"):
            continue
        minutes = int(match[2]) * (60 if match[3] == "GIO" else 1)
        y = i.cy + 27
        if not _use_button(im, y) or not _owned(im, items, y):
            continue
        if any(abs(a.cy-y) < 44 and 850 < a.cx < 1060 and "MUA" in a.norm for a in items):
            continue
        # The description repeats the duration. Reject conflicting readings.
        descriptions = [a.norm.replace(" ", "") for a in items
                        if 405 < a.cx < 820 and abs(a.cy-y) < 10 and a.score > .70]
        if not any(t.endswith("XUONG"+match[2]+match[3]) for t in descriptions):
            continue
        rows[Boost(not bool(match[1]), minutes)] = y
    return rows


def _best(options, left):
    # Save small stacks for the remainder. At equal duration save universal items.
    return max((b for b in options if b.minutes * 60 + RESERVE <= left),
               key=lambda b: (b.minutes, not b.universal), default=None)


def choose(im, items):
    if close(im):
        left = _clock(items)
        if left:
            rows = _rows(im, items)
            best = _best(rows, left)
            if best:
                return best.move(rows[best])


def _scroll(bot, p, down):
    if bot.dry_run or not close(frame(bot,p)) or bot.stop_requested() or p+"/" not in bot.device.foreground():
        return False
    start, end = (450, 290) if down else (290, 450)
    # Only drag the description column, away from every action button.
    bot.device.swipe(604, start, 604, end, 700)
    bot.sleep(.22 if getattr(bot,"fast_ui",False) is True else .85)
    # MuMu keeps gliding for several pixels, especially near either edge.
    # Do not bind OCR or a tap coordinate to a moving row.
    previous = frame(bot,p)
    for _ in range(16):
        if not close(previous):
            return False
        if bot.stop_requested():
            return False
        bot.sleep(.12)
        latest = frame(bot,p)
        if close(latest) and cv2.absdiff(previous[210:620,225:830], latest[210:620,225:830]).mean() < 1:
            return True
        previous = latest
    return False


def _spend_tap(bot,p,identify,baseline,seconds):
    # A stack may stay at the same position after a successful use.
    if getattr(getattr(bot,"device",None),"serial",None)!="emulator-5554":
        return checked_tap(bot,p,identify)
    start=time.monotonic()
    reads=0
    def reduced(i):
        nonlocal reads
        if not close(i) or reads>=4:
            return False
        reads+=1
        remaining=_clock_crop(i)
        elapsed=time.monotonic()-start
        return (remaining is not None and elapsed<seconds-2 and
                baseline-seconds-elapsed-5<=remaining<=baseline-seconds+2)
    return checked_tap(bot,p,identify,ready=reduced)

def _apply(bot, p, im, boost, y, left, started):
    def stable(latest):
        if not close(latest) or not _use_button(latest, y):
            return
        if cv2.absdiff(latest[y-42:y+43,211:1060], im[y-42:y+43,211:1060]).mean() >= 1.5:
            return
        if deadline - time.monotonic() >= boost.minutes * 60 + RESERVE:
            return boost.move(y)

    # Read a new frame to account for alliance help while inspecting the list.
    deadline = started + left
    checked_at = time.monotonic()
    check = frame(bot,p)
    if not stable(check):
        return False
    fresh = _clock_crop(check)
    if fresh is None or not boost.minutes * 60 + RESERVE <= fresh <= left:
        return False
    deadline = min(deadline, checked_at + fresh)
    return _spend_tap(bot,p,stable,fresh,boost.minutes*60)


def _same_stack(before,after,y):
    # Quantity bubble may hide the right end of the description.
    # Require the same icon, full title, and a fresh positive inventory count.
    if not close(after) or not _use_button(after,y):
        return False
    if cv2.absdiff(before[y-42:y+14,218:675],after[y-42:y+14,218:675]).mean()>.35:
        return False
    if cv2.absdiff(before[y+20:y+45,328:416],after[y+20:y+45,328:416]).mean()>.5:
        return False
    digits=read_text(cv2.resize(after[y+18:y+48,418:478],None,fx=4,fy=4))
    if len(digits)==1 and digits[0].score>.60 and re.fullmatch(r"[1-9]\d*",digits[0].norm):
        return True
    labels=read_text(cv2.resize(after[y+18:y+48,322:498],None,fx=3,fy=3))
    if len(labels)==1 and labels[0].score>.75 and re.fullmatch(r"DA SO HUU [1-9]\d*",labels[0].norm):
        return True
    # A quantity hint obscures the description but not the ownership line.
    return _owned(after,read_text(after),y)

def _hint_ocr(labels,y):
    hits=[]
    for label in labels:
        m=re.fullmatch(r"X *([1-9]\d?)",label.norm)
        if m and label.score>=.6 and 755<label.cx<805 and abs(label.cy-y)<12:
            hits.append(int(m.group(1)))
    return hits[0] if len(hits)==1 else None

def _suggestion(im,y):
    if not close(im) or not _use_button(im,y):
        return
    # OCR is already constrained to the fixed bubble center and the row has
    # verified speedup chrome. This also covers the darker x1 animation frame.
    full=_hint_ocr(read_text(im),y)
    if full:
        return full
    roi=im[y-32:y+33,700:850]
    ref=sample("boost_hint")
    if roi.shape!=ref.shape or any(cv2.absdiff(roi[:,a:b],ref[:,a:b]).mean()>9 for a,b in ((12,49),(108,146))):
        return
    counts=[]
    for scale in (2,3):
        labels=read_text(cv2.resize(roi[:,22:130],None,fx=scale,fy=scale))
        if len(labels)!=1 or labels[0].score<.55:
            counts=[]
            break
        m=re.fullmatch(r"X *([1-9]\d?)",labels[0].norm)
        if not m:
            counts=[]
            break
        counts.append(int(m[1]))
    if len(counts)==2 and counts[0]==counts[1]:
        return counts[0]
    # Small x1 glyphs can disappear when their tight crop is enlarged even
    # though full-frame OCR reads them. The bubble chrome above is already a
    # required template match; keep this fallback constrained to its center.
    return None

def _apply_hint(bot,p,im,boost,y,left,started):
    if bot.dry_run or not getattr(bot,"use_speedups",False):
        return
    count=_suggestion(im,y)
    if not count:
        return
    seconds=count*boost.minutes*60
    if seconds+RESERVE>left:
        return
    latest=frame(bot,p)
    if not close(latest) or not _use_button(latest,y):
        return
    fresh=_clock_crop(latest)
    if fresh is None or not seconds+RESERVE<=fresh<=left:
        return
    deadline=min(started+left,time.monotonic()+fresh-1)
    def verify(i):
        if not close(i) or not _use_button(i,y) or deadline-time.monotonic()<seconds+RESERVE:
            return
        # The quantity bubble pulses, so comparing the entire row makes a
        # valid x2 hint look like a changed stack. Keep the icon/title stable
        # and independently re-read the exact multiplier instead.
        if cv2.absdiff(im[y-42:y+14,218:675],i[y-42:y+14,218:675]).mean()>.65:
            return
        if _suggestion(i,y)!=count:
            return
        return "speedup_x%d"%count,780,y
    if verify(latest):
        if _spend_tap(bot,p,verify,fresh,seconds):
            return count
        # Never fall through to another spend when the multiplier is uncertain.
        return -1

def _spend(bot, p, *, research=False):
    known = set()
    scanning = True
    rewinding = False
    previous = None
    pending = None
    last_row=None
    used = scrolls = 0
    bot.build_seconds=None
    bot.no_fitting_boost=False
    bot.boost_verified=0
    bot.boost_error=None
    measured_at=None
    while not bot.stop_requested():
        started = time.monotonic()
        im = frame(bot,p)
        if not close(im):
            bot.boost_error="panel disappeared"
            break
        repeat=None
        fast=not research and getattr(bot,"fast_ui",False) is True
        # For known layouts verify inventory once, after reading the new timer.
        if pending and last_row and not scanning and not fast and not scrolls and not pending[1].universal:
            old,y=last_row
            if _same_stack(old,im,y):
                repeat=pending[1]
        if repeat or fast:
            left=_clock_crop(im)
            items=None
        else:
            items=read_text(im)
            left=_clock(items)
        if left is None and items is None:
            items=read_text(im)
            left=_clock(items)
        elif left is None:
            left=_clock_crop(im)
        if left is None:
            for _ in range(2):
                bot.sleep(.25)
                im=frame(bot,p)
                if not close(im):
                    break
                started=time.monotonic()
                left=_clock_crop(im)
                if left is not None:
                    repeat=items=None
                    break
            if left is None:
                bot.boost_error="unreadable timer"
                bot.build_seconds=None
                break
        instant=None
        bot.build_seconds=left
        if pending:
            before, boost = pending
            bot.boost_error="timer change unverified"
            if left > before - boost.minutes * 60 + 2 and not scrolls and last_row:
                fresh=frame(bot,p)
                if not close(fresh):
                    break
                reread=_clock_crop(fresh)
                if reread is not None and reread<=before-boost.minutes*60+2:
                    left=bot.build_seconds=reread
                    im=fresh
                    repeat=None
                    items=None
            if left > before - boost.minutes * 60 + 2:
                bot.log("Chưa xác nhận được mức giảm thời gian. Dừng dùng vật phẩm.")
                break
            if time.monotonic()-measured_at >= boost.minutes*60-2:
                break
            bot.boost_error=None
            bot.boost_verified+=1
            bot.log("Xác nhận đồng hồ giảm %d → %d giây.",before,left)
            bot.log("Đã dùng tăng tốc %s · còn %02d:%02d:%02d.", boost.label().replace("xây dựng","nghiên cứu") if research else boost.label(),
                    left // 3600, left // 60 % 60, left % 60)
            if fast and last_row and not scanning and left>=boost.minutes*60+RESERVE and used<MAX_USES:
                old,y=last_row
                if not scrolls:
                    instant=_fast_page(im,left)
                if instant==(boost,y) or (not instant and _same_stack(old,im,y)):
                    repeat=boost
            pending = None
        measured_at=started
        if left < 60 + RESERVE or used >= MAX_USES:
            break
        if repeat and repeat.minutes*60+RESERVE<=left:
            count=_apply_hint(bot,p,im,repeat,y,left,started)
            if count==-1:
                bot.boost_error="multiplier unverified"
                break
            if count:
                bot.log("Speedup x%d (%d min each)",count,repeat.minutes)
                pending=left,Boost(repeat.universal,repeat.minutes*count)
                last_row=None
                used+=1
                continue
            if not _apply(bot,p,im,repeat,y,left,started):
                bot.boost_error="stack or timer changed before tap"
                break
            last_row=im,y
            pending=left,repeat
            used+=1
            continue
        if fast and not scrolls:
            instant=instant or _fast_page(im,left)
            if instant:
                boost,y=instant
                if not _apply(bot,p,im,boost,y,left,started):
                    bot.boost_error="stack or timer changed before tap"
                    bot.log("Tăng tốc · kiểm tra lại vì đồng hồ hoặc hàng vật phẩm thay đổi.")
                    break
                last_row=im,y
                pending=left,boost
                scanning=False
                used+=1
                continue
        if items is None:
            items=read_text(im)
        rows = _rows(im,items,research=True) if research else _rows(im, items)
        known.update(rows)
        shop = any(i.norm.startswith("MUA") and i.cy > 190 for i in items)
        unchanged = previous is not None and cv2.absdiff(im[205:624,220:840],previous).mean() < 1.5
        best = _best(known, left)
        # MuMu can reopen midway down the list. Recover earlier building
        # stacks before committing to a universal stack or declaring empty.
        if not scrolls and _visible_best(rows,left,shop):
            scanning=False
        elif not used and not scrolls and (shop or (rows and all(b.universal for b in rows))):
            rewinding=True
        if rewinding:
            if unchanged or scrolls >= MAX_SCROLLS // 3:
                rewinding=False
                previous=None
                unchanged=False
                scrolls=0
            else:
                previous=im[205:624,220:840].copy()
                if not _scroll(bot,p,False):
                    break
                scrolls+=1
                continue
        if not scanning and not best and previous is None and rows and scrolls==0:
            scanning=True
        if unchanged and not scanning and best not in rows:
            # A stack can vanish when a row moves. Fall back only to a
            # currently verified option instead of scrolling at the boundary.
            known = set(rows)
            best = _best(known, left)
        if shop or unchanged or scrolls >= MAX_SCROLLS // 2 or (best and best.minutes == (left-RESERVE)//60):
            scanning = False
        if not scanning and not best:
            bot.no_fitting_boost=bool(known and shop and not (last_row and _use_button(im,last_row[1]) and _suggestion(im,last_row[1])))
            break
        if not scanning and best in rows:
            if not _apply(bot, p, im, best, rows[best], left, started):
                bot.boost_error="stack or timer changed before tap"
                break
            known.discard(best)
            last_row=im,rows[best]
            pending = left, best
            used += 1
            previous = None
            continue
        if scrolls >= MAX_SCROLLS:
            break
        # Find the desired stack again; never reuse an old tap position.
        down = scanning or (bool(rows) and best > max(rows))
        previous = im[205:624,220:840].copy()
        if not _scroll(bot, p, down):
            break
        scrolls += 1


def use(bot,p):
    from .hall_goal import selected,BUILDINGS
    if bot.dry_run or not getattr(bot, "use_speedups", False):
        return False
    bot.build_seconds=None
    bot.no_fitting_boost=False
    bot.boost_error=None
    im=frame(bot,p)
    if not arrow(im) and not checked_tap(bot,p,timer):
        return False
    im=frame(bot,p)
    name=selected(im,read_text(im))
    if name not in BUILDINGS or not checked_tap(bot,p,arrow,ready=close):
        bot.log("Speedup: unverified building or arrow")
        return False
    if not close(frame(bot,p)):
        bot.log("Speedup: panel not ready")
        return False
    bot.log("Speedup: %s",name)
    _spend(bot,p)
    if bot.build_seconds is not None:
        bot.log("Tăng tốc · đồng hồ còn %d giây",bot.build_seconds)
    if bot.stop_requested():
        return False
    from .recovery import review_error
    if bot.boost_error:
        review_error(bot,"speedup "+bot.boost_error,frame(bot,p))
    if not checked_tap(bot,p,close,ready=lambda j:not close(j)):
        return False
    if bot.boost_error or not bot.boost_verified:
        if not bot.boost_error:
            bot.log("Tăng tốc · chưa dùng vật phẩm.")
        return False
    return True


def iron_button(i):
    from .swordsman import progress
    if progress(i) and same(i,"iron_busy",(743,134,854,166)):
        return "iron_speedups",800,152

def research_button(i):
    from .academy import _research_tree
    if iron_button(i):
        return iron_button(i)
    if not (_research_tree(i) and same(i,"iron_busy",(743,134,854,166))):
        return
    text=i[139:163,498:634]
    ref=sample("iron_busy")[139:163,498:634]
    if cv2.matchTemplate(text,ref,cv2.TM_CCOEFF_NORMED).item()>.82:
        return "research_speedups",800,152

def research(bot,p):
    if (bot.dry_run or bot.stop_requested() or getattr(bot,"use_speedups",False) is not True
            or bot.device.serial!="emulator-5554" or time.monotonic()<getattr(bot,"_iron_retry",0)):
        return
    if not research_button(frame(bot,p)):
        return
    bot._iron_retry=time.monotonic()+300
    if not checked_tap(bot,p,research_button,ready=close):
        return
    bot.log("Tăng tốc nghiên cứu · Học viện")
    _spend(bot,p,research=True)
    if bot.boost_error:
        from .recovery import review_error
        review_error(bot,"research speedup "+bot.boost_error,frame(bot,p))
    bot.log("Học viện · %d lượt tăng tốc đã xác minh · còn %s giây",bot.boost_verified,bot.build_seconds)
    if not bot.stop_requested():
        from .academy import _research_tree
        checked_tap(bot,p,close,ready=lambda j:_research_tree(j) or research_button(j))
