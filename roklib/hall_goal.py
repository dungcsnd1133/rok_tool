"""Follow the game's building dependency links. No instant/paid actions."""
import re
import cv2
from .auto import frame, sample, same, checked_tap
from .city import navigate, icon
from .ocr import read_text
from .work import city_visible, act
from .bot import BotStopped

HALL = "TOATHICHINH"
# Verified prerequisites shown by the level 7 hall and its dependency panels.
REQUIRED6={"MODA","NHAKETGIAO","TUONGTHANH","NHAKHO"}
# Fixed dependency panels whose tiny red level line is known to disappear from
# full-screen OCR.  Keep this keyed by the exact owner and target level: the
# larger ``<building> Cap`` line alone is not safe for arbitrary panels.
TRUNCATED_PREREQUISITES={(HALL,7):REQUIRED6,
                         ("TUONGTHANH",6):{"NHAKETGIAO"}}
NAMES = {HALL:"hall","NHAMAYGO":"mill","TUONGTHANH":"wall",
         "NHAKETGIAO":"social","DOANHTRAI":"barracks"}
BUILDINGS = set(NAMES) | {"NONGTRAI","MODA","MOVANG","BENHVIEN","HOCVIEN","NHAKHO",
    "KHO","TRUNGTAMLIENMINH","TRUONGBAN","TRUONGBANCUNG","TRAIBANCUNG","CHUONGNGUA",
    "TRAMTRINHSAT","THAPCANH","NHAHANG","QUANRUOU","XUONGCONGTHANH","TRUNGTAMGIAODICH"}
def key(i):
    return i.norm.replace(" ","")


def duration(s):
    # Vietnamese OCR sometimes reads the final letter of GIỜ as 8.
    s=re.sub(r"^(\d{1,2})GI8([0-5]?\d)PHUT$",r"\1GIO\2PHUT",s.replace(" ","")) if "GI8" in s else s
    short_hour=re.fullmatch(r"(\d{1,2})GI([0-5]?\d)PHUT",s.replace(" ",""))
    if short_hour:
        return int(short_hour[1])*3600+int(short_hour[2])*60
    s=s.replace("PHIT","PHUT").replace("PHOT","PHUT")
    hms=re.fullmatch(r"(\d{1,2}) ([0-5]\d) ([0-5]\d)",s)
    if hms:
        h,m,sec=map(int,hms.groups())
        return h*3600+m*60+sec
    units=re.fullmatch(r"(?:(\d+)GIO)?(?:(\d+)PHUT)?(?:(\d+)GIAY)?",s.replace(" ",""))
    if units:
        h,m,sec=(int(v or 0) for v in units.groups())
        return h*3600+m*60+sec
    return 0


def blue(img,x,y):
    area=img[y-10:y+12,x-42:x+42]
    return cv2.countNonZero(cv2.inRange(area,(175,105,0),(255,255,125)))>790


def _hall8_shortage(img,items):
    # Verified 1280x720 hall panel. Ignore red prerequisite labels below the prices.
    if img.shape[:2]!=(720,1280):
        return False
    def matches(label,x,y):
        return [i for i in items if i.score>=.75 and key(i)==label
                and abs(i.cx-x)<=15 and abs(i.cy-y)<=10]
    if len(matches("NANGTOATHICHINHLENCAP8",638,85))!=1 or len(matches("CAPDO78",716,182))!=1:
        return False
    for x in (724,860):
        price=matches("818K",x,430)
        if len(price)!=1:
            return False
        i=price[0]
        if not (40<=i.w<=65 and 15<=i.h<=30):
            return False
        crop=img[i.y:i.y+i.h,i.x:i.x+i.w]
        if cv2.countNonZero(cv2.inRange(crop,(0,0,160),(158,158,255)))<.10*i.w*i.h:
            return False
    return True


def panel_step(img,items,expected=None):
    titles=[key(i) for i in items if 450<i.cx<830 and 50<i.cy<110 and i.score>=.68]
    if len(titles)!=1:
        return None
    title=re.fullmatch(r"NANG([A-Z]+)LENCAP(\d{1,2})",titles[0])
    if not title:
        return None
    name,num=title.groups()
    level=int(num)
    if name not in BUILDINGS or (expected and name!=expected):
        return None
    if level>11 or (level==11 and name!=HALL):
        return ("goal",name) if name==HALL else None
    # Academy's passive research-speed stat is not a speedup transaction.
    def unsafe(i):
        stat=key(i)
        if (name=="HOCVIEN" and 640<i.cx<865 and 205<i.cy<315
                and stat.startswith("TANGTOCDO") and "NGHIEN" in stat):
            return False
        return re.search("XACNHAN|CANHBAO|TANGTOC|DAQUY|MUANGAY|THUE",key(i))
    if any(unsafe(i) for i in items):
        return None
    if not same(img,"mill_panel",(1074,62,1109,101)):
        return None
    # The hall 10 panel wraps the wall level into a tiny second line.
    # Require both labels and both Go controls, even when OCR omits "Đi".
    if (name,level)==(HALL,10):
        def label_at(x):
            return {key(t) for t in items if abs(t.cx-x)<45 and 598<t.cy<630 and t.score>=.72}
        if (label_at(764) & {"TUONGTHANHCAP","TUONGTHANHCAPDO9"}
                and "HOCVIENCAPDO9" in label_at(965)):
            ref=sample("hall_requirements")[555:593,912:1018]
            def go_button(x):
                crop=img[555:593,x-53:x+53]
                return (blue(img,x,574) and cv2.absdiff(crop,ref).mean()<5 and
                        cv2.matchTemplate(crop,ref,cv2.TM_CCOEFF_NORMED).max()>.97)
            if go_button(764) and go_button(965):
                return "follow","TUONGTHANH",764,574
    links=[]
    for i in items:
        if key(i)!="DI" or i.score<.54 or not (660<i.cx<1060 and 545<i.cy<590):
            continue
        # Long prerequisite names can wrap across two OCR lines (for example
        # TRUNG TAM / LIEN MINH CAP DO 8).  Join only the tightly aligned text
        # directly below this verified Go button, then require a known building
        # followed by an explicit level marker.
        below=sorted((j for j in items if abs(j.cx-i.cx)<60
                      and 16<j.cy-i.cy<58 and j.score>=.65),key=lambda j:j.cy)
        label="".join(key(j) for j in below)
        match=re.fullmatch(r"([A-Z]+)CAP(?:DO)?\d{1,2}",label)
        labels=[match[1]] if match and match[1] in BUILDINGS-{name} else []
        if not labels and re.fullmatch(r"[A-Z]+CAP",label) and label[:-3] in BUILDINGS-{name}:
            # Tiny wrapped level text can disappear in full-screen OCR. Require
            # agreement on both tight crops, never infer the level from a title.
            from .ocr import _engine,normalize_text
            x,y=i.cx,i.cy
            reads,_=_engine().text_recognizer([img[y+39:y+62,x-33:x+32],img[y+37:y+63,x-38:x+36]])
            verified=[normalize_text(text).replace(" ","") for text,score in reads if score>=.54]
            if len(verified)==2 and verified[0]==verified[1] and re.fullmatch("DO(?:[1-9]|1[01])",verified[0]):
                labels=[label[:-3]]
        allowed=TRUNCATED_PREREQUISITES.get((name,level),())
        if not labels and allowed:
            # RapidOCR can omit the small red second line "do 6" while still
            # reading the larger "<building> Cap" line (view-1018e39e).
            # Hall 7 has a fixed, verified set of level-6 prerequisites, so
            # this narrow fallback remains unambiguous.  Do not generalize it
            # to other hall levels or arbitrary buildings.
            truncated=re.fullmatch(r"([A-Z]+)CAP",label)
            if truncated and truncated[1] in allowed:
                labels=[truncated[1]]
        if len(labels)==1 and labels[0] in BUILDINGS-{name} and blue(img,i.cx,i.cy):
            links.append(("follow",labels[0],i.cx,i.cy))
    if links:
        priority=("TUONGTHANH","DOANHTRAI","TRUNGTAMLIENMINH","HOCVIEN","NHAMAYGO")
        return min(links,key=lambda link:priority.index(link[1]) if link[1] in priority else len(priority))
    if any(key(i)=="DI" for i in items):
        return None
    # Red price text or warning: close and collect, never tap a resource dialog.
    prices=[i for i in items if 660<i.cx<1090 and 397<i.cy<468 and re.fullmatch(r"\d+[KM]?",key(i))]
    red=sum(cv2.countNonZero(cv2.inRange(img[i.y:i.y+i.h,i.x:i.x+i.w],(0,0,160),(158,158,255))) for i in prices)
    if red>12 or any("KHONGDU" in key(i) or "THIEU" in key(i) for i in items):
        return ("short",name,level)
    if not prices:
        return None
    # Require the normal blue button and a separate duration, not a gem amount.
    buttons=[i for i in items if key(i)=="NANGCAP"]
    if len(buttons)!=1 or buttons[0].score<.72:
        return None
    button=buttons[0]
    if not (930<button.cx<1030 and 510<button.cy<561 and blue(img,button.cx,button.cy)):
        return None
    times=[duration(i.norm) for i in items if abs(i.cx-button.cx)<68 and
           14<i.cy-button.cy<49 and i.score>=.57 and duration(i.norm)>0]
    if len(times)!=1:
        return None
    return ("upgrade",name,level,times[0],button.cx,button.cy)


def green(img):
    ref=icon("arrow")
    score=cv2.matchTemplate(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),ref,cv2.TM_CCOEFF_NORMED)
    _,peak,_,(a,b)=cv2.minMaxLoc(score)
    x,y=a+ref.shape[1]//2,b+ref.shape[0]//2
    blue_,g,r=map(int,img[y,x])
    if peak>.92 and g>max(blue_,r)+50 and 120<x<1180 and 150<y<655:
        return ("open_upgrade",x,y)
    # Seasonal/era themes repaint the upgrade arrow gold (for example the
    # "Thời kỳ đồ sắt" hall button).  The shape is an exact match for a
    # reference captured on device 1; keep the gray-peak and gold-centre
    # checks strict so ordinary gold UI (badges, coins, titles) is ignored.
    theme=sample("theme_upgrade_arrow")
    if theme is not None and img.shape==theme.shape:
        gray=cv2.cvtColor(theme,cv2.COLOR_BGR2GRAY)[396:472,364:434]
        hits=cv2.matchTemplate(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),gray,cv2.TM_CCOEFF_NORMED)
        _,tpeak,_,(ta,tb)=cv2.minMaxLoc(hits)
        tx,ty=ta+gray.shape[1]//2,tb+gray.shape[0]//2
        tb_,tg,tr=map(int,img[ty,tx])
        if tpeak>.93 and tr>=180 and tg>=120 and tr-tb_>=90 and tg-tb_>=50 and 120<tx<1180 and 150<ty<655:
            return ("open_upgrade",tx,ty)


def selected(img,items):
    if green(img) and same(img,"hall7_name",(354,47,510,72)) and same(img,"hall7_name",(391,82,467,101)):
        return HALL
    for i in items:
        if key(i) in BUILDINGS and i.score>.65 and (48 if key(i)==HALL else 80)<i.cy<385 and 160<i.cx<1100:
            b,g,r=map(int,cv2.mean(img[i.cy-10:i.cy+10,i.cx-76:i.cx+76])[:3])
            if b>r+45 and b>g+15:
                return key(i)
    return None


def confirmed(bot,p,step):
    if step[0] not in ("follow","upgrade"):
        return False
    title_changed=False
    for _ in range(5):
        if bot.stop_requested():
            raise BotStopped("STOP")
        img=frame(bot,p)
        again=panel_step(img,read_text(img))
        if not again:
            if title_changed:
                return False
            continue
        if again[:-2]!=step[:-2] or any(abs(a-b)>4 for a,b in zip(again[-2:],step[-2:])):
            return False
        x,y=again[-2:]
        # Tutorial glow moves across any timed upgrade. Wait for the same
        # verified button to reappear without relaxing the pixel threshold.
        for _ in range(10 if step[0]=="upgrade" else 1):
            if bot.stop_requested():
                raise BotStopped("STOP")
            latest=frame(bot,p)
            delta=cv2.absdiff(img,latest)
            if delta[52:114,405:890].mean()>3:
                # The upgrade panel title/background can still be animating
                # after OCR has already found the button.  Re-read the whole
                # panel instead of treating a wide animation as navigation.
                # A genuinely changed panel will fail the fresh step match.
                if step[0]=="upgrade":
                    title_changed=True
                    bot.sleep(1)
                    break
                return False
            if blue(latest,x,y) and delta[y-22:y+38,x-54:x+54].mean()<=3:
                if bot.stop_requested() or p+"/" not in bot.device.foreground():
                    raise BotStopped("STOP")
                bot.tap(x,y,2.2,step[0])
                return True
    return False


def construction_time(img,items):
    ref=sample("mine_busy4")
    if ref is None:
        return 0
    scores=cv2.matchTemplate(img[120:592,140:1100],ref[389:414,572:597],cv2.TM_CCOEFF_NORMED)
    _,peak,_,(x,y)=cv2.minMaxLoc(scores)
    if peak>.90 or (peak>.71 and city_visible(img)):
        x,y=x+140,y+120
        crop=img[y:y+25,x+26:x+135]
        for label in read_text(cv2.resize(crop,None,fx=4,fy=4)):
            if label.score>.72 and re.fullmatch(r"\d{1,2} [0-5]\d [0-5]\d",label.norm):
                if peak<=.90:
                    # A partly obscured timer can only trigger a short recheck.
                    return min(30,duration(label.norm))
                return duration(label.norm)
    for i in items:
        if not (180<i.cx<1110 and 130<i.cy<595 and i.score>.6 and duration(i.norm)):
            continue
        area=img[i.cy-24:i.cy+24,i.cx-118:i.cx-48]
        scores=cv2.matchTemplate(area,ref[389:414,572:597],cv2.TM_CCOEFF_NORMED)
        if scores.max()>.9:
            return duration(i.norm)
    return 0


def at_wall7(img):
    if city_visible(img) and not green(img):
        return cv2.matchTemplate(img[176:468,480:883],sample("wall7_corner"),cv2.TM_CCOEFF_NORMED).max()>.90
    return False

def hall_at_edge(img):
    if city_visible(img) and not green(img):
        scores=cv2.matchTemplate(img[32:183,275:750],sample("hall7_edge"),cv2.TM_CCOEFF_NORMED)
        if scores.max()>.93:
            return True
        hall=find_hall(img)
        return bool(hall and hall[0]=="select_hall" and hall[2]<105)
    return False

def stable_hall(img):
    if not city_visible(img) or green(img):
        return
    _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(img,sample("hall7_body"),cv2.TM_CCOEFF_NORMED))
    if score>.94 and 160<x<980 and 42<y<430:
        return "select_hall",x+64,y+77

def find_hall(img):
    stable=stable_hall(img)
    if stable:
        return stable
    move=navigate(img,"hall")
    if move:
        return move
    if not city_visible(img) or green(img):
        return
    ref=sample("hall7_dark")
    _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(img,ref,cv2.TM_CCOEFF_NORMED))
    if score>.93 and 165<x<970 and 75<y<435:
        return "select_hall",x+72,y+85
    for key,x0,y0 in (("center_night6",490,207),("ready_all",380,114)):
        ref=sample(key)[y0:y0+146,x0:x0+122]
        _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(img,ref,cv2.TM_CCOEFF_NORMED))
        if score>.93 and 180<x<1000 and 65<y<430:
            return "select_hall",x+61,y+73
    for key in ("night4","town_roster"):
        ref=sample(key)[124:280,372:506]
        scores=cv2.matchTemplate(img,ref,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(x,y)=cv2.minMaxLoc(scores)
        if peak>.94 and 180<x<1000 and 65<y<430:
            return "select_hall",x+67,y+78

def city_step(img,items):
    remaining=construction_time(img,items)
    if remaining:
        return ("wait",remaining)
    name=selected(img,items)
    if name:
        # A selected building can outlive the radial action bar when the
        # bottom city menu is collapsed.  In that state OCR still identifies
        # the building, but there is no green action arrow to follow.  Restore
        # the verified menu instead of treating the city as unrecognised.
        from .pilot2 import expand_menu
        restore=expand_menu(img)
        if restore:
            return restore
        if name==HALL and any(key(i)=="CAPDO11" and i.score>.75 for i in items):
            return ("goal",name)
        move=green(img)
        if move:
            return ("arrow",name,*move[-2:])
        return None
    if city_visible(img):
        hall=find_hall(img)
        if hall:
            return hall
    return None

def hall_selection_retry(retries):
    """Bound transient two-frame hall mismatches without authorizing a tap."""
    retries+=1
    return retries,retries>=3


def pinned_hall3(im):
    from .hammer import hammer
    if hammer(im) and cv2.absdiff(im[206:273,13:190],sample("pinned_hall3")).mean()<7:
        return ("hall_quest",98,240)

def clear_selection(im):
    from .speedups import arrow
    from .hammer import hammer
    if not hammer(im) or not (green(im) or arrow(im)):
        return None
    grass=cv2.inRange(cv2.cvtColor(im,cv2.COLOR_BGR2HSV),(28,75,45),(55,220,225))
    grass[:170]=grass[595:]=0
    grass[:,:220]=grass[:,1070:]=0
    distance=cv2.distanceTransform(grass,cv2.DIST_L2,5)
    # Never select a gap between radial controls (e.g. tavern chest).
    _,cx,cy=green(im) or arrow(im)
    distance[max(0,cy-135):cy+135,max(0,cx-260):cx+260]=0
    for x,y in ((832,560),(368,548),(928,480),(336,224),(864,256)):
        if distance[y,x]>24:
            return "deselect",x,y
    _,radius,_,point=cv2.minMaxLoc(distance)
    if radius>30:
        return ("deselect",*(round(v/16)*16 for v in point))


def alliance_request(im):
    if not city_visible(im):
        return
    icon=sample("wall_help")[237:277,944:984]
    arrow=sample("mine_busy4")[389:414,572:597]
    scores=cv2.matchTemplate(im,arrow,cv2.TM_CCOEFF_NORMED)
    _,peak,_,(x,y)=cv2.minMaxLoc(scores)
    x,y=x+12,y+12
    if peak<.91 or not (150<x<1100 and 150<y<595):
        return
    area=im[y-148:y-36,x-80:x+148]
    _,match,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(area,icon,cv2.TM_CCOEFF_NORMED))
    if match>.91:
        return "request_alliance_help",x-60+a,y-128+b


def south_wall_view(im):
    if not city_visible(im) or green(im):
        return False
    ref=sample("south_wall8")[415:499,338:636]
    return cv2.matchTemplate(im[345:556,224:798],ref,cv2.TM_CCOEFF_NORMED).max()>.90

def east_view(im):
    if city_visible(im) and not green(im):
        ref=sample("east_store")[244:503,977:1056]
        return cv2.matchTemplate(im[100:595,740:1170],ref,cv2.TM_CCOEFF_NORMED).max()>.88

def collapsed_unknown_city(im):
    """A safe city view whose command menu is already collapsed.

    This is the last-resort camera recovery state: both persistent city
    controls must be present, no building may be selected, and the collapsed
    menu toggle must be positively identified.
    """
    if not city_visible(im) or green(im):
        return False
    from .pilot2 import expand_menu
    return expand_menu(im) == ("expand_city_menu",1230,669)

QUEST_ROWS={
    "NONGTRAI":("farm_side4","farm_quest4",282,63,233,4),
    "DOANHTRAI":("farm_side4","farm_quest4",363,55,399,4),
    "NHAKHO":("east_store","store_quest4",282,63,233,4),
    "THAPCANH":("east_store","store_quest4",363,55,399,2),
}

def quest_building(im):
    if not city_visible(im) or green(im):
        return
    for name,(side,_,y,h,_,_) in QUEST_ROWS.items():
        ref=sample(side)[y:y+h,15:165]
        if cv2.matchTemplate(im[268:450,:195],ref,cv2.TM_CCOEFF_NORMED).max()>.88:
            return name

def quest_go(im,name):
    from .hammer import close_quests
    if close_quests(im)!=("close_quests",1091,82):
        return
    _,sheet,_,_,y,_=QUEST_ROWS[name]
    if all(same(im,sheet,box) for box in ((314,y-63,617,y-16),(940,y-19,1071,y+20))):
        return "quest_"+name,1002,y

def open_book(im):
    if city_visible(im):
        icon=sample("city6")[220:260,20:56]
        scores=cv2.matchTemplate(im[130:268,14:65],icon,cv2.TM_CCOEFF_NORMED)
        _,score,_,(x,y)=cv2.minMaxLoc(scores)
        if score>.96:
            return "quests",x+37,y+148

def wait_quest_sheet(bot,p,attempts=12):
    """Wait for the animated quest sheet to expose its verified close chrome."""
    from .hammer import close_quests
    for _ in range(attempts):
        sheet=frame(bot,p)
        if close_quests(sheet):
            return sheet
        if bot.stop_requested():
            return None
        bot.sleep(.5)
    return None

def hire_ticket(im):
    if all(same(im,"notice_warehousebusy",box) for box in (
        (506,62,775,103),(895,462,1061,514),(920,489,1012,517),(902,534,1047,563))):
        return "hire_builder_ticket",979,487

def assign_builder(im):
    if all(same(im,"notice_secondbuilder",box) for box in (
        (457,63,792,100),(897,370,1062,417),(229,360,330,437))):
        return "assign_second_builder",978,394

def busy_close(im):
    if all(same(im,"builder_wait",box) for box in ((505,64,765,105),(1074,62,1109,101),(200,145,1050,202))):
        return "close_busy",1091,82

QUEST_UPGRADES={(name,row[-1]) for name,row in QUEST_ROWS.items()} | {("DOANHTRAI",3)}

def close_upgrade(im):
    if same(im,"mill_panel",(1074,62,1109,101)) and any(
        re.fullmatch(r"NANG[A-Z]+LENCAP\d{1,2}",key(i)) and i.score>.75 and 55<i.cy<106 and 450<i.cx<830 for i in read_text(im)):
        return "close_upgrade",1091,82

def busy_seconds(items):
    for item in items:
        if 425<item.cx<850 and 290<item.cy<335 and item.score>.65:
            clock=re.search(r"(\d\d [0-5]\d [0-5]\d)$",item.norm)
            if clock:
                return duration(clock.group(1)) or 5
    return 60

def teleport_warning(i):
    return all(same(i,"teleport8",b) for b in ((585,60,689,97),(343,190,447,290),(476,196,914,292),(294,378,985,469),(367,542,566,593),(716,542,913,593)))

def advance_advisor(bot,p,im):
    """Advance a verified campaign story page while the hall loop is active."""
    from .campaign import advisor_story
    if not advisor_story(im):
        return False
    return checked_tap(bot,p,advisor_story)

def run_goal(bot,p,execute=False):
    from .features import current,KEYS
    enabled=current()
    if execute and len(enabled)!=len(KEYS):
        bot.log("AUTO · nhóm đã bật %s",", ".join(sorted(enabled)))
    from .hammer import build, hammer, tab, space_tip, store_tree, tree
    if execute:
        bot.fast_ui=bot.device.fast_capture=True
    initial=frame(bot,p)
    if execute:
        # An interrupted run may have left the list open. Re-enter from a
        # verified construction before considering any items.
        from .speedups import close as close_speedups
        if close_speedups(initial):
            if not checked_tap(bot,p,close_speedups):
                return "check screen"
            initial=frame(bot,p)
        from .campaign import quick_deploy,campaign,sarka_tutorial
        if "quests" in enabled and (quick_deploy(initial) or sarka_tutorial(initial)):
            from .recovery import recover
            if campaign(bot,p,1,True,timeout=180) not in ("completed","defeat limit") or not recover(bot,p):
                return "check screen"
            initial=frame(bot,p)
    from .notices import exit_event
    from . import roster,tavern
    if execute and exit_event(initial):
        from .notices import run as finish_event
        if "notices" in enabled: finish_event(bot,p)
        if exit_event(frame(bot,p)) and not checked_tap(bot,p,exit_event):
            return "check screen"
        initial=frame(bot,p)
    if "tavern" in enabled and execute and (tavern.key_confirm(initial) or tavern.room(initial) or tavern.confirm(initial) or tavern.enter(initial) or tavern.new_hero(initial)):
        if tavern.run(bot,p)!="city":
            return "check screen"
        initial=frame(bot,p)
    if "commanders" in enabled and execute and roster.guided_success(initial):
        checked_tap(bot,p,roster.guided_success)
        initial=frame(bot,p)
    if "commanders" in enabled and execute and roster.star_tutorial(initial):
        for _ in range(4):
            if not checked_tap(bot,p,roster.star_tutorial):
                break
        initial=frame(bot,p)
    if "commanders" in enabled and execute and roster.guided_stars(initial):
        roster.finish_guide(bot,p)
        initial=frame(bot,p)
    if execute and (roster.star_material(initial) or roster.star_page(initial)):
        if not checked_tap(bot,p,lambda im:("resume_roster",40,40) if roster.star_material(im) or roster.star_page(im) else None):
            return "check screen"
        initial=frame(bot,p)
    if "commanders" in enabled and execute and roster.welcome(initial):
        if not checked_tap(bot,p,roster.welcome):
            return "check summon"
        initial=frame(bot,p)
        if roster.page(initial) and checked_tap(bot,p,lambda i:("close_roster",41,39) if roster.page(i) else None):
            initial=frame(bot,p)
    resumed_roster= "commanders" in enabled and execute and roster.page(initial)
    if resumed_roster:
        if roster.run(bot,p)!="city":
            return "check screen"
        initial=frame(bot,p)
    from .hammer import close_decor, close_quests
    if execute and close_quests(initial):
        from .hammer import collect_rewards
        if "quests" not in enabled or collect_rewards(bot,p)<0 and close_quests(frame(bot,p)):
            if not checked_tap(bot,p,close_quests):
                return "check quests"
        initial=frame(bot,p)
    if execute and close_decor(initial):
        if not checked_tap(bot,p,close_decor):
            return "check decorations"
        initial=frame(bot,p)
    if execute:
        from .hammer import hospital_preview
        from .construction import cancel_target
        if cancel_target(initial):
            identify=hospital_preview if hospital_preview(initial) else cancel_target
            if not checked_tap(bot,p,identify,ready=lambda im:not cancel_target(im)):
                return "check placement"
            initial=frame(bot,p)
    if "hammer" in enabled and execute and (tab(initial,"economy6") or tab(initial,"military6") or space_tip(initial) or store_tree(initial) or tree(initial)):
        result=build(bot,p)
        if result!="menu complete":
            return result
    recentered=False
    expected=None
    misses=0
    path=[]
    pending=None
    import time
    from .care import maintain, panel
    from . import queues
    if execute and queues.close_irrigation(initial):
        from .academy import _close_tree
        if not checked_tap(bot,p,queues.close_irrigation):
            return "check research"
        checked_tap(bot,p,_close_tree)
        initial=frame(bot,p)
    remaining=construction_time(initial,read_text(initial)) if execute and city_visible(initial) else 0
    now=time.monotonic()
    builder_until=now+remaining if remaining else 0
    next_training=0
    fallback=False
    side_until={}
    from .quest_planner import QuestPlanner
    pilot_planner = None
    if execute and bot.device.serial == "emulator-5554":
        pilot_planner = vars(bot).setdefault("quest_planner", QuestPlanner())
    next_badge=vars(bot).setdefault("notice_after",{})
    next_badge["offers"]=max(next_badge.get("offers",0),getattr(bot,"next_offer_check",0))
    next_rewards=0
    next_hammer=vars(bot).get("hammer_after",0)
    next_scan=0
    next_study=0
    help_sent=False
    objective=None
    objective_limit=0
    next_care=0
    from .recovery import invite,recover
    next_support=now+120 if remaining else 0
    next_speed=now
    next_chests=now+300 if remaining else 0
    next_roster=now+600 if resumed_roster else 0
    campaigns=0
    campaign_resume=0
    battle_since=None
    campaign_priority=now+45
    next_main=0
    loop_retries=0
    verify_retries=0
    select_retries=0
    next_second=0
    from .quest_loop import help_all
    next_help=0
    hall_done=False
    menu_retries=0
    from .guided import scout_intro
    guide_last=None
    guide_count=0
    while not bot.stop_requested():
        img=frame(bot,p)
        if execute and exit_event(img):
            next_badge["events"]=time.monotonic()+300
            if not checked_tap(bot,p,exit_event,ready=lambda i:not exit_event(i)):
                return "check screen"
            misses=0
            continue
        if execute and battle_since is not None:
            from .military_auto import _home
            if _home(img) and checked_tap(bot,p,_home):
                misses=0
                next_main=0
                continue
        from . import aethel
        from .guided import home as world_home
        if execute and not expected and not path and not city_visible(img) and world_home(img) and not scout_intro(img):
            if checked_tap(bot,p,world_home):
                bot.log("Trở về thành từ bản đồ · kiểm tra nhiệm vụ.")
                misses=next_main=0
                continue
        reward_step=aethel.afk(img) if "quests" in enabled and execute and not city_visible(img) else None
        if reward_step and time.monotonic()>=getattr(bot,"afk_retry",0):
            if checked_tap(bot,p,aethel.afk):
                bot.afk_retry=time.monotonic()+(60 if reward_step[0]=="claim_afk" else 2)
                misses=0
                continue
        rescue_goal=aethel.campaign_go(img) if "quests" in enabled and execute and time.monotonic()>=getattr(bot,"flag_after",0) else None
        if rescue_goal:
            bot.flag_after=time.monotonic()+900
            if checked_tap(bot,p,lambda i:rescue_goal if aethel.campaign_go(i)==rescue_goal else None):
                from .campaign import campaign
                bot.log("Gặp Nạn · Báo Thù, mục tiêu ải %s",rescue_goal[0].split("stage")[-1])
                result=campaign(bot,p,3,True,timeout=260)
                bot.log("Báo Thù · %s",result)
                if result not in ("completed","defeat limit","stopped"):
                    from .recovery import review_error
                    review_error(bot,"rescue campaign "+result,frame(bot,p))
                if result=="stopped":
                    return "stopped"
                battle_since=time.monotonic()
                next_main=misses=0
                continue
        if "quests" in enabled and execute and aethel.on_map(img):
            event=aethel.action(img)
            if event and checked_tap(bot,p,aethel.action):
                bot.log("Æthelflæd Gặp Nạn · %s",event[0])
                if event[0]=="aethel_close":
                    bot.visit_after=time.monotonic()+900
                next_main=next_rewards=misses=0
                bot.sleep(1)
                continue
            bot.sleep(.6)
            misses+=1
            if misses>=8:
                return "check screen"
            continue
        if "quests" in enabled and execute and not expected and not path and time.monotonic()>=getattr(bot,"rescue_after",0) and aethel.badge(img):
            bot.rescue_after=time.monotonic()+90
            if checked_tap(bot,p,aethel.badge):
                misses=0
                continue
        # A main quest can launch consecutive battles. Service finished troops
        # first, with a cooldown so an unreadable panel cannot starve quests.
        if "training" in enabled and (execute and not expected and not path and time.monotonic()>=next_training
                and city_visible(img) and not green(img) and not ("quests" in enabled and time.monotonic()>=next_main and open_book(img))):
            ready_unit=queues.ready(img)
            if not ready_unit:
                for kind in ("infantry","stable","range","siege"):
                    ready_unit=queues.idle(img,kind)
                    if ready_unit:
                        break
            if ready_unit and ready_unit[0] in {"collect_range","collect_infantry","collect_stable","collect_siege","infantry","stable","range","siege"}:
                bot.log("Kiểm tra trại trước nhiệm vụ · %s",ready_unit[0])
                result=queues.cycle(bot,p,check_study=False)
                next_training=time.monotonic()+45
                next_scan=time.monotonic()+12
                if result!="city":
                    return result
                continue
        if "quests" in enabled and (execute and not expected and not path and time.monotonic()>=getattr(bot,"flag_after",0)
                and next_main-time.monotonic()>90 and time.monotonic()>=getattr(bot,"visit_after",0) and not green(img) and aethel.visit(img)):
            bot.visit_after=time.monotonic()+900
            if checked_tap(bot,p,aethel.visit):
                misses=0
                continue
        if execute and queues.panel_close(img):
            if "training" in enabled and queues.start(bot,p):
                bot.log("Huấn luyện · tiếp tục lô quân trên bảng đang mở.")
                next_training=time.monotonic()+15
                next_main=misses=0
                continue
            if not checked_tap(bot,p,queues.panel_close):
                return "check screen"
            bot.log("Đã thoát bảng huấn luyện còn mở · kiểm tra nhiệm vụ chính.")
            next_training=time.monotonic()+90
            next_main=misses=0
            campaign_priority=time.monotonic()+60
            continue
        from .campaign import active_battle
        if execute and active_battle(img):
            if battle_since is None:
                bot.log("Báo Thù · game tự chuyển ải, chờ kết quả.")
                battle_since=time.monotonic()
            misses=0
            # An automatic campaign can last longer than one battle.
            stage=img[5:74,605:673].copy()
            prior=getattr(bot,"campaign_stage_image",None)
            if prior is None or cv2.absdiff(prior,stage).mean()>12:
                bot.campaign_stage_image=stage
                battle_since=time.monotonic()
            if time.monotonic()-battle_since>180:
                return "check screen"
            bot.sleep(2)
            continue
        if execute and advance_advisor(bot,p,img):
            misses=0
            continue
        if execute and battle_since is not None:
            from .military_auto import _home
            if _home(img):
                from .recovery import recover
                if recover(bot,p):
                    next_main=0
                    campaign_priority=time.monotonic()+45
                    battle_since=None
                    continue
        battle_since=None
        intro=scout_intro(img) if "quests" in enabled and execute else None
        if intro:
            guide_count=guide_count+1 if intro==guide_last else 1
            guide_last=intro
            if guide_count>6 or not checked_tap(bot,p,lambda i:intro if scout_intro(i)==intro else None):
                return "check screen"
            if intro[0]=="scope_barbarian":
                from . import guided
                if not checked_tap(bot,p,guided.army) or not checked_tap(bot,p,guided.march):
                    return "check screen"
                bot.sleep(12)
                checked_tap(bot,p,guided.home)
            if intro[0]=="scope_rescue":
                bot.sleep(9)
            expected=objective=None
            path=[]
            misses=0
            continue
        if "quests" in enabled and execute and same(img,"scope_board",(9,10,69,68)):
            from . import guided
            if guided.axe(img) or guided.rescue_go(img):
                result=guided.run(bot,p,on_board=True)
                if result=="check screen":
                    return result
                misses=0
                continue
        if "quests" in enabled and execute and not expected and not path:
            from importlib.util import find_spec
            if find_spec("roklib.pilot2"):
                from . import pilot2
                if pilot2.tick(bot,p,img):
                    misses=0
                    continue
            if bot.device.serial=="127.0.0.1:16416" and not city_visible(img):
                from . import world
                if world.tick(bot,p,img):
                    misses=0
                    continue
        if "quests" in enabled and (execute and not expected and not path
                and time.monotonic()>=getattr(bot,"scope_next",0) and not green(img)):
            from . import guided
            if guided.side(img):
                result=guided.run(bot,p)
                bot.scope_next=max(getattr(bot,"scope_next",0),time.monotonic()+45)
                if result=="check screen":
                    return result
                continue
        if execute and teleport_warning(img):
            if not checked_tap(bot,p,lambda i:("keep_teleports",812,566) if teleport_warning(i) else None):
                return "screen changed"
            bot.hold_hall8=True
            bot.log("Chờ quyết định về Dịch Chuyển Lính Mới, tiếp tục chăm thành.")
            pending=expected=objective=None
            path=[]
            builder_until=0
            checked_tap(bot,p,close_upgrade)
            checked_tap(bot,p,clear_selection)
            continue
        if execute and tavern.leave(img):
            if not checked_tap(bot,p,tavern.leave):
                return "screen changed"
            expected=objective=None
            path=[]
            next_chests=time.monotonic()+600
            misses=0
            continue
        if "build" in enabled and "quests" in enabled and execute and not expected and not path and time.monotonic()>=next_main and pinned_hall3(img):
            if checked_tap(bot,p,pinned_hall3):
                expected=HALL
                next_main=time.monotonic()+60
                continue
        from .speedups import arrow as active_build
        if "build" in enabled and execute and getattr(bot,"use_speedups",False) is True and time.monotonic()>=next_speed and city_visible(img):
            from .speedups import timer,use
            if (active_build(img) or (not expected and not path and not green(img) and timer(img))) and not alliance_request(img):
                next_speed=time.monotonic()+30
                if use(bot,p) or (bot.build_seconds is not None and not bot.boost_error):
                    expected=objective=None
                    path=[]
                    left=getattr(bot,"build_seconds",None)
                    if left is not None:
                        builder_until=time.monotonic()+left
                        next_speed=time.monotonic()+(30 if left>75 else 90)
                        if getattr(bot,"no_fitting_boost",False) is True:
                            next_speed=time.monotonic()+min(left+2,300)
                            bot.log("No matching boost; next check in %ds",min(left+2,300))
                        if left<=75:
                            next_main=builder_until
                    else:
                        next_speed=time.monotonic()+120
                continue
        if execute and active_build(img) and city_visible(img):
            if checked_tap(bot,p,clear_selection):
                expected=objective=None
                path=[]
                if builder_until<=time.monotonic():
                    builder_until=time.monotonic()+30
                continue
        if "build" in enabled and execute and not recentered and not expected and not path and city_visible(img) and hall_at_edge(img):
            if hall_at_edge(frame(bot,p)) and not bot.stop_requested() and p+"/" in bot.device.foreground():
                bot.device.swipe(374,502,430,676,750)
                recentered=True
                bot.sleep(2)
                continue
        if "alliance" in enabled and execute and not expected and not path and time.monotonic()>=next_help and help_all(img):
            if checked_tap(bot,p,help_all):
                next_help=time.monotonic()+4
                bot.log("Đã ưu tiên trợ giúp đồng minh.")
            continue
        from . import guided
        if "quests" in enabled and execute and guided.resolved(img):
            if not guided.finish_reward(bot,p):
                return "check screen"
            continue
        if "quests" in enabled and execute and guided.unlock(img) and checked_tap(bot,p,guided.unlock):
            misses=0
            continue
        if execute and close_quests(img):
            from .hammer import collect_rewards
            if "quests" not in enabled or collect_rewards(bot,p)<0:
                checked_tap(bot,p,close_quests)
                next_rewards=time.monotonic()+30
            else:
                next_rewards=time.monotonic()+30
                next_main=0
            continue
        if execute and busy_close(img):
            left=busy_seconds(read_text(img))
            if not checked_tap(bot,p,busy_close):
                return "check builder"
            if not city_visible(frame(bot,p)):
                checked_tap(bot,p,close_upgrade)
            builder_until=time.monotonic()+left
            objective=expected=pending=None
            path=[]
            bot.log("Thợ bận thêm %d giây. Quay lại nhiệm vụ sau.",left)
            continue
        from .skills import tutorial as skill_guide
        if execute and skill_guide(img):
            if not recover(bot,p):
                return "check skills"
            misses=0
            continue
        if "training" in enabled and execute and queues.tutorial(img):
            if checked_tap(bot,p,queues.tutorial):
                next_training=0
                continue
        if execute and invite(img):
            if not recover(bot,p):
                return "check screen"
            img=frame(bot,p)
        if "alliance" in enabled and execute and not help_sent and alliance_request(img):
            if checked_tap(bot,p,alliance_request):
                help_sent=True
                bot.log("Đã bấm yêu cầu liên minh trợ giúp xây dựng.")
                continue
        if execute and not expected and not path and green(img) and clear_selection(img):
            if checked_tap(bot,p,clear_selection):
                misses=0
                continue
        # After a win, re-read the pinned objective before optional chores.
        priority="quests" in enabled and execute and time.monotonic()>=next_main and open_book(img)
        if execute and not priority and not expected and not path and city_visible(img) and not green(img):
            from . import notices,support_auto
            now=time.monotonic()
            from .hammer import pending_build,quests,collect_rewards
            if "quests" in enabled and now>=next_rewards and quests(img):
                result=collect_rewards(bot,p)
                next_rewards=time.monotonic()+(60 if result>=0 else 30)
                if result<0:
                    checked_tap(bot,p,close_quests)
                continue
            if "hammer" in enabled and now>=next_hammer and pending_build(img):
                next_hammer=now+1200
                bot.hammer_after=now+300
                bot.log("Kiểm tra công trình kinh tế và quân sự trong búa.")
                result=build(bot,p)
                if result!="menu complete":
                    return result
                img=frame(bot,p)
            for badge in (notices.badges(img) if "notices" in enabled else ()):
                if now<next_badge.get(badge[0],0):
                    continue
                names={"mail":"Thư","events":"Sự kiện người mới","calendar":"Lịch sự kiện","offers":"Quà miễn phí","bag":"Đạo cụ mới"}
                bot.log("Kiểm tra chấm đỏ · %s",names[badge[0]])
                if badge[0]=="offers":
                    bot.next_offer_check=now+3600
                next_badge[badge[0]]=now+180
                notices.run(bot,p,badge)
                next_badge[badge[0]]=time.monotonic()+(3600 if badge[0]=="offers" else 180)
                if not support_auto._return(bot,p):
                    return "check screen"
                img=frame(bot,p)
                break
            if "training" in enabled and now>=next_scan:
                next_scan=now+12
                if now>=next_training and queues.south_view(img) and queues.center_camps(bot,p):
                    img=frame(bot,p)
                done=queues.ready(img) or queues.finished_saw(img)
                if done or (now>=next_training and any(queues.idle(img,k) for k in ("stable","range","infantry","siege"))):
                    result=queues.cycle(bot,p,check_study=bool(done and done[0] in ("collect_irrigation","collect_research")))
                    next_training=time.monotonic()+45
                    if result!="city":
                        return result
                    img=frame(bot,p)
        if "quests" in enabled and execute and not expected and city_visible(img) and not green(img):
            now=time.monotonic()
            if now>=next_main and open_book(img):
                from .quest_loop import main_action,next_building
                from .hammer import main_tab,claim
                if not checked_tap(bot,p,open_book,ready=close_quests):
                    from .recovery import review_error
                    review_error(bot,"quest book click failed",img)
                    next_main=time.monotonic()+10
                    bot.sleep(1)
                    continue
                checked_tap(bot,p,main_tab)
                sheet=wait_quest_sheet(bot,p)
                if sheet is None:
                    return "check quests"
                if "tavern" in enabled and tavern.quest(sheet):
                    if not checked_tap(bot,p,tavern.quest):
                        return "check quests"
                    if tavern.run(bot,p,one_silver=True)!="city":
                        return "check screen"
                    next_main=time.monotonic()+10
                    continue
                from .quest_loop import reward,take_main
                if reward(sheet)==("claim_main",1002,233):
                    advanced=take_main(bot,p,sheet)
                    if not advanced:
                        from .recovery import review_error
                        review_error(bot,"main reward transition unverified",frame(bot,p))
                    if not checked_tap(bot,p,close_quests):
                        return "check quests"
                    next_main=0 if advanced else time.monotonic()+10
                    continue
                if reward(sheet):
                    from .hammer import collect_rewards
                    collected=collect_rewards(bot,p)
                    if collected<=0:
                        from .recovery import review_error
                        review_error(bot,"quest reward not verified",sheet)
                        checked_tap(bot,p,close_quests)
                    next_main=0 if collected>0 else time.monotonic()+15
                    next_rewards=time.monotonic()+30
                    continue
                primary=main_action(sheet)
                if primary!="technology":
                    bot.sword_priority=False
                if primary in ("barb4","heal_one"):
                    from . import pinned
                    if not pinned.run(bot,p,primary):
                        from .recovery import review_error
                        review_error(bot,"main quest "+primary,frame(bot,p))
                        return "check screen"
                    next_main=time.monotonic()+(100 if primary=="barb4" else 6)
                    fallback=True
                    continue
                if primary=="feather":
                    from . import feather
                    if not feather.run(bot,p):
                        return "check research"
                    next_study=time.monotonic()+90
                    next_main=0
                    fallback=True
                    continue
                if primary=="iron":
                    from . import iron
                    if time.monotonic()<getattr(bot,"iron_check",0):
                        if not checked_tap(bot,p,close_quests):
                            return "check quests"
                        bot.log("Gia công sắt đang nghiên cứu · xử lý việc khác.")
                    elif not iron.run(bot,p):
                        return "check research"
                    next_main=bot.iron_check
                    next_study=next_main
                    fallback=True
                    continue
                if primary=="technology" and pilot_planner and time.monotonic()<getattr(bot,"_sword_wait_until",0):
                    primary="sword_wait"
                    next_study=bot._sword_wait_until
                if primary=="technology" and bot.device.serial=="emulator-5554":
                    from . import swordsman
                    if swordsman.quest(sheet):
                        bot.sword_priority=True
                        next_study=time.monotonic()+900
                        result=swordsman.run(bot,p)
                        bot.log("Nhiệm vụ Kiếm sĩ · %s",result)
                        if result=="academy" and "build" in enabled:
                            objective=expected="HOCVIEN"
                            objective_limit=8
                            path=[]
                        elif result=="check":
                            from .recovery import review_error
                            review_error(bot,"sword requirement",frame(bot,p))
                            if not swordsman.leave(bot,p):
                                return "check screen"
                        now=time.monotonic()
                        if result in ("busy","waiting","started"):
                            bot._sword_wait_until=max(getattr(bot,"_sword_wait_until",0),
                                                      now+(180 if result=="waiting" else 120))
                            next_main=now+8
                            next_study=bot._sword_wait_until
                        else:
                            next_main=now+45
                        fallback=True
                        continue
                if primary=="technology":
                    # The academy queue owns the validated Cua tay level-1
                    # recipe. Route this exact objective to that existing flow.
                    if not checked_tap(bot,p,close_quests):
                        return "check quests"
                    next_study=0
                    next_training=0
                    next_main=time.monotonic()+45
                    fallback=True
                    continue
                from .recovery import review_error
                if primary in ("blocked",None):
                    review_error(bot,"main quest blocked",sheet)
                campaign_priority=0
                if pilot_planner:
                    now=time.monotonic()
                    slot="build" in enabled and (now>=builder_until or (now>=next_second and builder_until-now>90))
                    if slot:
                        choice=pilot_planner.choose(sheet,primary,pending,now,
                            hold=getattr(bot,"hold_hall8",False) is True,
                            paused=primary=="sword_wait" or (primary=="campaign" and now<campaign_resume) or
                                   (primary=="telescope" and now<getattr(bot,"scope_next",0)))
                        if not choice and primary in ("sword_wait","blocked",None) and now>=getattr(bot,"_side_scan_after",0):
                            from .quest_loop import more_sides
                            bot._side_scan_after=now+150
                            bot._side_scan_end=time.monotonic()+15
                            bot.log("Quét tiếp danh sách nhiệm vụ phụ.")
                            sheet,choice=more_sides(bot,p,sheet,lambda row:
                                pilot_planner.choose(row,primary,pending,time.monotonic(),paused=True))
                            if not close_quests(sheet):
                                return "check quests"
                            if reward(sheet):
                                from .hammer import collect_rewards
                                result=collect_rewards(bot,p)
                                if result<0:
                                    return "check quests"
                                next_main=time.monotonic()+5
                                continue
                        if choice:
                            label,name,num,action=choice
                            def identify_row(i):
                                from .quest_loop import building_rows
                                if label=="phụ":
                                    return action if action in building_rows(i,side_only=True) else None
                                return action if next_building(i)==action else None
                            ok=checked_tap(bot,p,identify_row,ready=lambda i:not close_quests(i) and green(i))
                            pilot_planner.record((name,num),time.monotonic(),ok,label=="phụ")
                            if not ok:
                                latest=frame(bot,p)
                                review_error(bot,"quest navigation unverified "+action[0],latest)
                                if not close_quests(latest):
                                    return "check quest navigation"
                            else:
                                if now<builder_until:
                                    next_second=time.monotonic()+180
                                objective=expected=name
                                objective_limit=num
                                path=[]
                                next_main=time.monotonic()+15
                                bot.log("Nhiệm vụ %s · đã thấy nút nâng, kiểm tra %s cấp %d",label,name,num)
                                continue
                elif "build" in enabled:
                    if isinstance(primary,tuple) and not (getattr(bot,"hold_hall8",False) is True and primary==(HALL,8)) and (now>=builder_until or (
                            now>=next_second and builder_until-now>90 and primary!=pending
                            and primary[0] in {HALL,"TUONGTHANH","DOANHTRAI","TRUNGTAMLIENMINH","HOCVIEN","TRUONGBAN"})):
                        if now<builder_until:
                            next_second=now+180
                        name,num=primary
                        action=("quest_%s_%d"%primary,1002,235)
                        if checked_tap(bot,p,lambda i:action if next_building(i)==action else None):
                            # Quest navigation pans the camera before the upgrade arrow appears.
                            for _ in range(8):
                                if bot.stop_requested() or green(frame(bot,p)):
                                    break
                                bot.sleep(.35)
                            objective=expected=name
                            objective_limit=num
                            path=[]
                            bot.log("Nhiệm vụ chính · nâng %s lên cấp %d",name,num)
                            continue
                        review_error(bot,"main quest go failed "+str(primary),sheet)
                    if primary=="blocked" and (now>=builder_until or (now>=next_second and builder_until-now>90)):
                        side=next_building(sheet,side_only=True)
                        if side and now>=side_until.get(side,0):
                            _,name,num=side[0].split("_")
                            if name!=HALL and (name,int(num))!=pending and checked_tap(bot,p,lambda i:side if next_building(i,side_only=True)==side else None):
                                next_second=time.monotonic()+180
                                side_until[side]=time.monotonic()+180
                                objective=expected=name
                                objective_limit=int(num)
                                path=[]
                                next_main=time.monotonic()+90
                                bot.log("Nhiệm vụ phụ · nâng %s lên cấp %s",name,num)
                                continue
                if not checked_tap(bot,p,close_quests):
                    return "check quests"
                if primary=="telescope" and time.monotonic()<getattr(bot,"scope_next",0):
                    next_main=min(bot.scope_next,time.monotonic()+180)
                    continue
                if primary=="telescope":
                    result=guided.run(bot,p)
                    bot.log("Kính Thiên Văn · %s",result)
                    if result=="check screen":
                        return result
                    if result=="sent":
                        next_main=time.monotonic()+45
                        continue
                if primary=="campaign" and now>=campaign_resume:
                    if campaigns>=3:
                        campaigns=0
                    from . import military_auto
                    bot.log("Ưu tiên nhiệm vụ chính · Con Đường Báo Thù")
                    bot.last_campaign_won=False
                    result=military_auto.run(bot,p,train=False)
                    if bot.last_campaign_won:
                        campaigns=0
                        campaign_priority=time.monotonic()+60
                        misses=0
                    elif result in ("completed","defeat limit"):
                        campaigns+=1
                        if campaigns>=3:
                            campaign_resume=time.monotonic()+900
                    else:
                        bot.log("Chiến dịch · chưa xác nhận kết quả, không tính thua · %s",result)
                    next_main=0
                    if result=="completed" and campaigns<3:
                        continue
                    bot.log("Tạm dừng chiến dịch · %s · %d lượt chưa thắng",result,campaigns)
                next_main=time.monotonic()+(30 if primary in ("blocked","sword_wait") else 90)
                if primary=="sword_wait":
                    next_main=min(next_main,bot._sword_wait_until)
                fallback=True
                if primary in ("blocked",None):
                    bot.log("AUTO chưa nhận diện được mục tiêu chính · đã yêu cầu kiểm tra.")
                elif primary=="campaign":
                    bot.log("Báo Thù · tạm nghỉ giữa các lượt.")
                else:
                    bot.log("Đang chờ điều kiện nhiệm vụ %s · chuyển việc khác.",primary)
                if isinstance(primary,tuple) and builder_until>now:
                    next_main=min(next_main,builder_until)
                continue
        paused_hall=getattr(bot,"hold_hall8",False) is True and not expected and not path
        waiting=builder_until>time.monotonic() and not expected
        maintenance="build" not in enabled or waiting or paused_hall or fallback
        if "training" in enabled and execute and maintenance and time.monotonic()>=next_training and city_visible(img) and ("build" not in enabled or fallback or paused_hall or builder_until>time.monotonic()+30):
            fallback=False
            bot.log("Kiểm tra nhiệm vụ luyện quân và Học viện.")
            if not queues.ready(img):
                queues.center_camps(bot,p)
            check_study=time.monotonic()>=next_study
            result=queues.cycle(bot,p,check_study=check_study)
            if check_study:
                next_study=time.monotonic()+180
            next_training=time.monotonic()+45
            if result!="city":
                return result
            img=frame(bot,p)
        if execute and maintenance and city_visible(img) and not green(img):
            if "tavern" in enabled and time.monotonic()>=next_chests:
                next_chests=time.monotonic()+600
                result=tavern.run(bot,p)
                bot.log("Nhà Kết Giao · %s",result)
                if result not in ("city","skip"):
                    return "check screen"
                img=frame(bot,p)
            if "quests" in enabled and time.monotonic()>=next_main and open_book(img):
                continue
            if "commanders" in enabled and time.monotonic()>=next_roster and ("quests" not in enabled or next_main-time.monotonic()>45):
                next_roster=time.monotonic()+600
                result=roster.run(bot,p)
                bot.log("Chỉ huy · %s",result)
                if result not in ("city","skip"):
                    return "check screen"
                continue
        if "care" in enabled and execute and time.monotonic()>=next_care and (panel(img) or (maintenance and city_visible(img))):
            bot.log("Kiểm tra thu hoạch và bệnh viện.")
            maintain(bot,p)
            next_care=time.monotonic()+90
            img=frame(bot,p)
        if execute and "build" not in enabled:
            if close_upgrade(img):
                checked_tap(bot,p,close_upgrade)
            bot.sleep(2)
            continue
        if paused_hall and city_visible(img) and not green(img):
            bot.sleep(4)
            continue
        direct=stable_hall(img) if execute and not expected and not path and not waiting and not hall_done else None
        if direct and not construction_time(img,[]):
            if checked_tap(bot,p,stable_hall,ready=green):
                expected=HALL
                misses=0
                continue
        items=read_text(img)
        step=panel_step(img,items,expected)
        if (execute and not step and bot.device.serial=="127.0.0.1:16416"
                and _hall8_shortage(img,items)):
            bot.log("Máy 2 · Dừng AUTO · Tòa thị chính 7 → 8 thiếu lương thực và gỗ "
                    "(cần 81,8K mỗi loại). Hãy kiểm tra tài nguyên và điều kiện nâng cấp thủ công.")
            return "stopped"
        if not step and expected and selected(img,items)==expected and green(img):
            step=("arrow",expected,*green(img)[-2:])
        step=step or city_step(img,items)
        if not step and expected and city_visible(img) and green(frame(bot,p)) and select_retries<2:
            select_retries+=1
            bot.sleep(.35)
            continue
        if not step and city_visible(img):
            # The expanded command menu can cover the lower city while an
            # unusual camera position leaves no recognisable hall anchor.
            # Collapse only a positively identified menu, then rescan.
            from .pilot2 import collapse_menu
            step=collapse_menu(img)
        if not step and waiting and city_visible(img) and not green(img):
            step=("wait",max(1,int(builder_until-time.monotonic())))
        if execute and step and step[0]=="wait":
            builder_until=time.monotonic()+step[1]
        elif execute and not expected and builder_until>time.monotonic() and city_visible(img) and (not step or step[0] in ("select_hall","arrow")):
            step=("wait",int(builder_until-time.monotonic()))
        if objective and step and step[0]=="upgrade" and (step[1]!=objective or step[2]>objective_limit):
            return "check quest level"
        if step and step[0]=="upgrade" and not path and step[1]!=HALL and not objective:
            if checked_tap(bot,p,close_upgrade):
                checked_tap(bot,p,clear_selection)
                continue
            return "check prerequisite"
        if not execute:
            bot.log("Mục tiêu cấp 11 · %s",step)
            return "preview"
        if not step:
            if not expected and not recentered and at_wall7(img) and at_wall7(frame(bot,p)) and not bot.stop_requested() and p+"/" in bot.device.foreground():
                bot.device.swipe(430,383,820,642,770)
                recentered=True
                misses=0
                bot.sleep(.65)
                continue
            if not expected and not recentered and south_wall_view(img) and south_wall_view(frame(bot,p)) and not bot.stop_requested() and p+"/" in bot.device.foreground():
                bot.device.swipe(420,260,438,620,820)
                recentered=True
                bot.sleep(1)
                continue
            if not recentered and east_view(img) and east_view(frame(bot,p)) and not bot.stop_requested() and p+"/" in bot.device.foreground():
                bot.device.swipe(436,417,880,441,850)
                recentered=True
                bot.sleep(2)
                continue
            if not expected and not recentered and collapsed_unknown_city(img) and collapsed_unknown_city(frame(bot,p)) and not bot.stop_requested() and p+"/" in bot.device.foreground():
                # The hall can be outside all known civilization-specific
                # anchors after the command menu is collapsed.  One bounded
                # drag toward the city center is safe; never repeat it in the
                # same session without first recognizing another state.
                bot.device.swipe(430,383,820,642,770)
                recentered=True
                misses=0
                bot.sleep(2)
                continue
            from .military_auto import _home
            if _home(img) and recover(bot,p):
                expected=None
                path=[]
                misses=0
                continue
            if not recentered and hammer(img) and same(img,"south6",(340,465,823,565)):
                latest=frame(bot,p)
                if hammer(latest) and same(latest,"south6",(340,465,823,565)) and not bot.stop_requested():
                    bot.device.swipe(422,377,683,712,800)
                    recentered=True
                    bot.sleep(2)
                    continue
            misses+=1
            if misses==2:
                from .recovery import review_error
                review_error(bot,"unrecognized screen after retry",img)
            reader=getattr(bot.device,"sdk_reader",None)
            if misses==2 and reader is not None and reader.proc is not None:
                reader.close()
                reader.retry=time.monotonic()+30
                bot.log("Đọc lại qua ADB trong 30 giây vì chưa nhận diện được màn hình SDK.")
            bot.log("Chưa xác định được bước an toàn (%d).",misses)
            if misses>=4:
                return "check screen"
            bot.sleep(3)
            continue
        bot.log("Tòa thị chính 11 · %s",step)
        action=step[0]
        if action!="select_hall":
            select_retries=0
        if action in ("expand_city_menu","collapse_city_menu"):
            menu_retries+=1
            if menu_retries>3:
                from .recovery import review_error
                review_error(bot,"city menu did not toggle",img)
                return "screen changed"
        else:
            menu_retries=0
        if action=="expand_city_menu":
            # The bottom city menu can be collapsed while a building is still
            # selected (no green arrow reachable).  Restore it once and rescan;
            # the guard above bounds repeated toggles so AUTO cannot spin here.
            from .pilot2 import expand_menu
            if not checked_tap(bot,p,expand_menu):
                return "screen changed"
            misses=0
            bot.sleep(1)
            continue
        if action=="collapse_city_menu":
            from .pilot2 import collapse_menu
            if not checked_tap(bot,p,collapse_menu):
                return "screen changed"
            misses=0
            bot.sleep(1)
            continue
        if action=="goal":
            hall_done=True
            expected=objective=None
            if not checked_tap(bot,p,clear_selection) and not checked_tap(bot,p,close_upgrade):
                return "check city"
            bot.sleep(15)
            continue
        if hall_done and action=="select_hall":
            bot.sleep(20)
            continue
        if action=="wait":
            if objective:
                objective=expected=None
            misses=0
            expected=None
            if "training" in enabled and step[1]>30 and time.monotonic()>=next_training and city_visible(img) and not green(img):
                fallback=True
                continue
            if getattr(bot,"use_speedups",False) is True and step[1]>75 and time.monotonic()>=next_speed:
                from .speedups import use
                next_speed=time.monotonic()+45
                if use(bot,p) and bot.build_seconds is not None:
                    builder_until=time.monotonic()+bot.build_seconds
                continue
            if step[1]>90 and city_visible(img) and not green(img):
                now=time.monotonic()
                if "notices" in enabled and "alliance" in enabled and now>=next_support:
                    from . import support_auto
                    next_support=now+900
                    support_auto.run(bot,p,include_quests=False)
                    continue
            delay=max(2,min(step[1]+2,60,int(next_training-time.monotonic())+1)) if step[1]>30 else step[1]+2
            bot.log("Thợ còn %d giây · kiểm tra lại sau %d giây.",step[1],delay)
            bot.sleep(min(delay,5))
            continue
        if action=="select_hall":
            path=[]
            expected=HALL
            def same_hall(i):
                target=find_hall(i)
                if target and target[0]==step[0] and max(abs(target[j]-step[j]) for j in (1,2))<=18:
                    return step
            if not checked_tap(bot,p,same_hall,ready=green):
                # A tutorial pointer can arrive between checked_tap's two
                # verification frames and temporarily cover the hall.  No tap
                # occurred, so re-read a bounded number of times rather than
                # reporting a false screen change (view-27838a37).
                select_retries,exhausted=hall_selection_retry(select_retries)
                if exhausted:
                    return "screen changed"
                bot.sleep(1)
                continue
            select_retries=0
        elif action=="arrow":
            if not expected and step[1] in REQUIRED6 and pending!=(step[1],6):
                expected=step[1]
            if not expected and step[1]!=HALL:
                if checked_tap(bot,p,clear_selection):
                    continue
                from .auto import return_city
                if not return_city(bot,p):
                    return "check city"
                continue
            if expected and expected!=step[1]:
                return "wrong building"
            expected=step[1]
            if not checked_tap(bot,p,green):
                return "screen changed"
        elif action=="short":
            objective=None
            if not checked_tap(bot,p,lambda im: ("close",1091,82) if same(im,"mill_panel",(1074,62,1109,101)) else None):
                return "check cost"
            from .auto import return_city
            if green(frame(bot,p)):
                checked_tap(bot,p,clear_selection)
            if not return_city(bot,p):
                return "check city"
            act(bot,"harvest",p,"execute")
            expected=None
            path=[]
            delay=30
            bot.log("Thiếu tài nguyên · đã thử thu hoạch, kiểm tra lại sau %d giây.",delay)
            bot.sleep(delay)
        elif action=="follow":
            if objective:
                if not checked_tap(bot,p,close_upgrade):
                    return "check quest prerequisite"
                checked_tap(bot,p,clear_selection)
                objective=expected=None
                path=[]
                next_main=time.monotonic()+90
                continue
            if step[1] in path or len(path)>8:
                if not execute or loop_retries>=3 or not checked_tap(bot,p,close_upgrade):
                    return "dependency loop"
                checked_tap(bot,p,clear_selection)
                loop_retries+=1
                path=[]
                expected=None
                next_training=next_scan=0
                bot.log("Lặp điều kiện nâng cấp · kiểm tra lại thành lần %d/3",loop_retries)
                bot.sleep(10*loop_retries)
                continue
            if not confirmed(bot,p,step):
                return "screen changed"
            path.append(step[1])
            expected=step[1]
        elif action=="upgrade":
            if step[1:3]==pending:
                return "upgrade unverified"
            if not confirmed(bot,p,step):
                if verify_retries<2 and step[1] in (HALL,"HOCVIEN"):
                    verify_retries+=1
                    bot.sleep(2)
                    continue
                return "screen changed"
            verify_retries=0
            blocked=frame(bot,p)
            if hire_ticket(blocked) and step[3]>=300:
                if not checked_tap(bot,p,hire_ticket) or not checked_tap(bot,p,assign_builder):
                    return "check builder"
                # Confirm the same building, level, resource costs and timer again.
                if not confirmed(bot,p,step):
                    return "screen changed"
                bot.log("Đã dùng vé thợ xây 2 ngày và giao việc cho thợ thứ hai.")
                blocked=frame(bot,p)
            if busy_close(blocked) or teleport_warning(blocked):
                continue
            recentered=False
            pending=step[1:3]
            next_main=0
            objective=None
            help_sent=False
            next_care=0
            # Once construction starts there is no open dependency panel.
            # Re-read the hall prerequisites after rewards and commander care.
            expected=None
            path=[]
            bot.log("Đã yêu cầu nâng %s lên %d. Chờ %d giây rồi kiểm tra lại.",*pending,step[3])
            loop_retries=0
            next_speed=time.monotonic()
            builder_until=max(builder_until,time.monotonic()+step[3])
            next_training=0
            bot.sleep(3)
        misses=0
    return "stopped"
