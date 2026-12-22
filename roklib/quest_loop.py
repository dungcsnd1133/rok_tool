"""Read both quest lists, claim visible rewards and schedule supported jobs."""
import cv2
import re
from .auto import frame, checked_tap, sample
from .hammer import claim, close_quests, main_tab, daily_tab
from .ocr import read_text

def reward(im):
    action=claim(im)
    if action:
        return action
    tab=close_quests(im)
    if not tab:
        return
    top=263 if tab[0]=="close_daily" else 129
    ref=sample("daily6")[322:358,944:1066]
    scores=cv2.matchTemplate(im[top:650,915:1090],ref,cv2.TM_CCOEFF_NORMED)
    _,peak,_,(x,y)=cv2.minMaxLoc(scores)
    if peak>.96 and cv2.absdiff(im[top+y:top+y+36,915+x:1037+x],ref).mean()<9:
        return "claim_row",976+x,top+y+18

def descriptions(im,top):
    items=read_text(im)
    rows=[]
    go=sample("quest20")[218:251,949:1058]
    scores=cv2.matchTemplate(im[top:652,915:1090],go,cv2.TM_CCOEFF_NORMED)
    centers=[top+16+y for y,v in enumerate(scores.max(axis=1)) if v>.85]
    for t in items:
        if not (top<t.cy<633 and 320<t.cx<850 and t.score>.55):
            continue
        if t.x<300 or t.norm.startswith("THUONG") or len(t.norm)<7:
            continue
        if any(15<y-t.cy<44 for y in centers):
            rows.append(t.norm)
    return rows

def building(text):
    from .hall_goal import BUILDINGS
    m=re.fullmatch(r"NANG(?:CAP)?(?:MOT)?([A-Z]+?)(?:CUANGAI|CUABAN)?LENCAP(1[01]|[1-9])",text.replace(" ",""))
    if m and m[1] in BUILDINGS and (int(m[2])<=10 or m[1]=="TOATHICHINH"):
        # Vietnamese quests call the building Quán Rượu, its panel says Nhà Kết Giao.
        return ("NHAKETGIAO" if m[1]=="QUANRUOU" else m[1]),int(m[2])

def main_action(im):
    """Only the pinned main row may determine this decision."""
    if close_quests(im)!=("close_quests",1091,82):
        return None
    if claim(im)==("claim_main",1002,233):
        return "reward"
    from .pinned import identify
    job=identify(im)
    if job:
        return job
    from .iron import objective
    technology=objective(im)
    if technology:
        return technology
    if cv2.absdiff(im[162:221,316:712],sample("quest20")[162:221,316:712]).mean()<6:
        return "campaign"
    for line in read_text(im):
        if 192<line.cy<218 and 300<line.x<355 and line.score>.7:
            if "KINHTHIENVAN" in line.norm.replace(" ",""):
                return "telescope"
            if "CONDUONGBAOTHU" in line.norm.replace(" ",""):
                return "campaign"
            if line.norm.replace(" ","")=="NANGCAPCONGNGHEGIACONGSATLENCAP1":
                return "iron"
            if line.norm.replace(" ","")=="NANGCAPCONGNGHEGANLONGCHIMLENCAP1":
                return "feather"
            if line.norm.replace(" ","") in ("BATDAUNGHIENCUUCONGNGHE1",
                                              "BATDAUNGHIENCIUCONGNGHE1",
                                              "BATDAUNGHIENCTUCONGNGHE1"):
                return "technology"
            # Named research objectives (for example Kiếm Sĩ) use the same
            # safe Academy route as the generic "research technology 1"
            # objective.  The exact technology is chosen by the Academy
            # planner, so the quest parser must not require a fixed name.
            compact=line.norm.replace(" ","")
            if compact.startswith(("NGHIENCUUCONGNGHE", "NGHIENCIUCONGNGHE",
                                   "NGHIENCFUCONGNGHE")) and len(compact)>18:
                return "technology"
            target=building(line.norm)
            if target:
                return target
    return "blocked"

def next_building(im,*,side_only=False,exclude=()):
    return next(building_rows(im,side_only=side_only,exclude=exclude),None)

def building_rows(im,*,side_only=False,exclude=()):
    if close_quests(im)!=("close_quests",1091,82):
        return
    for t in sorted(read_text(im),key=lambda i:i.cy):
        target=building(t.norm)
        if not target or target in exclude or t.score<.72 or not 302<t.x<355:
            continue
        candidates=[398,532] if side_only else [235,398,532]
        if side_only and 313<t.cy<590:
            guess=round(t.cy+30)
            if all(abs(guess-cy)>12 for cy in candidates):
                tpl=sample("quest20")[218:251,949:1058]
                _,peak,_,(_,dy)=cv2.minMaxLoc(cv2.matchTemplate(im[guess-28:guess+29,935:1072],tpl,cv2.TM_CCOEFF_NORMED))
                if peak>.94:
                    candidates.append(guess+dy-12)
        for cy in candidates:
            if not 20<cy-t.cy<41:
                continue
            tpl=sample("quest20")[218:251,949:1058]
            if cv2.matchTemplate(im[cy-23:cy+23,935:1072],tpl,cv2.TM_CCOEFF_NORMED).max()>.94:
                yield "quest_%s_%d"%target,1002,cy

def help_all(im):
    from .work import city_visible
    if city_visible(im) and cv2.matchTemplate(im[570:620,906:960],sample("wall_help")[575:614,914:954],cv2.TM_CCOEFF_NORMED).max()>.97:
        return "help_all",934,594

def scan(bot,p):
    from .hall_goal import open_book
    if bot.dry_run or not checked_tap(bot,p,open_book):
        return set(),False
    checked_tap(bot,p,main_tab)
    jobs=set()
    complete=True
    for tab,top in (("close_quests",130),("close_daily",264)):
        if tab=="close_daily" and not checked_tap(bot,p,daily_tab):
            complete=False
            break
        prev=None
        for _ in range(24):
            im=frame(bot,p)
            if bot.stop_requested():
                return jobs,False
            if reward(im):
                if not checked_tap(bot,p,reward):
                    complete=False
                    break
                bot.sleep(1)
                prev=None
                continue
            if close_quests(im)!=(tab,1091,82):
                complete=False
                break
            body=im[top:645,320:850]
            if prev is not None and cv2.absdiff(body,prev).mean()<2:
                break
            prev=body.copy()
            jobs.update(descriptions(im,top))
            if bot.stop_requested() or p+"/" not in bot.device.foreground() or close_quests(frame(bot,p))!=(tab,1091,82):
                return jobs,False
            bot.device.swipe(640,595,640,375,880)
            bot.sleep(1.3)
        else:
            complete=False
    if not checked_tap(bot,p,close_quests):
        return jobs,False
    bot.log("Quét nhiệm vụ · %s", " | ".join(sorted(jobs)) or "chưa đọc được mục tiêu")
    for label in sorted(jobs):
        if any(word in label.replace(" ","") for word in ("BIETDANH","BANDO","MUA","DONGGOP","VATPHAM","LANGBOLAC","BAOVAY")):
            bot.log("Chờ thao tác chưa tự động hóa · %s",label)
    return jobs,complete


def main_changed(before,after):
    if close_quests(after)!=("close_quests",1091,82):
        return False
    def text(i):
        return i[169:218,319:685]
    return (cv2.absdiff(text(before),text(after)).mean()>5 and
            cv2.countNonZero(cv2.inRange(text(after),(180,180,180),(255,255,255)))>100)

def take_main(bot,p,sheet):
    if bot.dry_run or claim(sheet)!=("claim_main",1002,233):
        return False
    def same_row(i):
        if claim(i)==("claim_main",1002,233) and not main_changed(sheet,i):
            return claim(i)
    if not checked_tap(bot,p,same_row,initial=sheet):
        return False
    previous=None
    for _ in range(9):
        i=frame(bot,p)
        if main_changed(sheet,i):
            if previous is not None and not main_changed(previous,i):
                bot.log("Đã xác nhận nhiệm vụ chính chuyển sang mục tiêu mới.")
                return True
            previous=i
        else:
            previous=None
        bot.sleep(.15)
    return False


def more_sides(bot,p,sheet,choose):
    # Only scroll the lower task list. Never infer a main goal from a scrolled row.
    import time
    tab=("close_quests",1091,82)
    seen=[]
    for _ in range(6):
        if bot.stop_requested() or close_quests(sheet)!=tab or p+"/" not in bot.device.foreground():
            break
        current=frame(bot,p)
        if close_quests(current)!=tab or reward(current):
            return current,None
        body=current[335:621,315:861]
        if any(cv2.absdiff(body,old).mean()<2 for old in seen):
            break
        seen.append(body.copy())
        if time.monotonic()>bot._side_scan_end or bot.stop_requested():
            break
        bot.device.swipe(640,588,640,386,650)
        bot.sleep(.85)
        sheet=frame(bot,p)
        if close_quests(sheet)!=tab or reward(sheet):
            break
        if cv2.absdiff(body,sheet[335:621,315:861]).mean()<2:
            break
        result=choose(sheet)
        if result:
            return sheet,result
    return sheet,None
