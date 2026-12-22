"""Independent city queues while a builder is busy."""
import cv2
from .auto import frame, checked_tap, same, sample
from .work import city_visible

def finished_saw(im):
    if city_visible(im):
        tpl=sample("wall_wait6")[90:137,558:603]
        _,peak,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
        if peak>.91 and 200<x<1150 and 45<y<555:
            return "collect_research",x+22,y+23

def tutorial(im):
    if same(im,"wall_wait6",(201,469,660,510)) and cv2.matchTemplate(im[352:428,:192],sample("wall_wait6")[362:414,15:177],cv2.TM_CCOEFF_NORMED).max()>.83:
        return "quest_barracks",79,390

from .ocr import read_text
import re

def enough(items,cost,reserve=54400):
    for x in (847,970):
        values=[]
        for i in items:
            if i.cy>=40 or abs(i.cx-x)>=25 or i.score<=.65:
                continue
            if re.fullmatch(r"\d{1,3} \d{3}",i.norm):
                values.append(int(i.norm.replace(" ","")))
            elif re.fullmatch(r"\d{2,3} \dK",i.norm):
                values.append(int(i.norm.split()[0])*1000-100)
        if len(values)!=1 or values[0]<reserve+cost:
            return False
    return True

def train(im):
    for ref in ("infantry50","horse_train6","archer_train6","notice_trainSiege1"):
        if all(same(im,ref,box) for box in ((480,65,820,105),(582,140,663,213),(1008,401,1041,437),(894,565,1071,619))):
            if all(cv2.absdiff(im[467:496,x:x+50],sample(ref)[467:496,x:x+50]).mean()<3 for x in (750,920)):
                return ref,983,578
    labels=read_text(im)
    norms={i.norm.replace(" ","") for i in labels if i.score>=.65}
    if ("HUANLUYENQUANBAOVAY" in norms and "XEDUCTHANH" in norms and
            any(i.score>=.65 and i.norm.replace(" ","")=="HUANLUYEN" and
                940<i.cx<1030 and 555<i.cy<610 for i in labels) and
            len([i for i in labels if i.score>=.65 and i.norm.replace(" ","")=="12K"
                 and 740<i.cx<980 and 460<i.cy<500])==2):
        return "notice_trainSiege1",983,578

def batch_cost(im,items):
    if not any(all(same(im,ref,box) for box in ((480,65,820,105),(582,140,663,213),(894,565,1071,592)))
               for ref in ("horse_train6","infantry50","archer_train6")):
        return
    def label(x,y,threshold=.7):
        hits=[i.norm for i in items if abs(i.cx-x)<24 and abs(i.cy-y)<11 and i.score>=threshold]
        return hits[0] if len(hits)==1 else ""
    count=label(1025,422,.5)
    timer=label(982,604)
    if not count or not re.fullmatch(r"\d{2} \d{2} \d{2}",timer):
        # Exclude the hourglass and slider which OCR sometimes merges into the digits.
        from .ocr import _engine,normalize_text
        reads,_=_engine().text_recognizer([im[404:440,994:1058],im[410:436,999:1050],
                                           im[595:616,953:1033],im[592:616,954:1032]])
        def agreed(pair):
            if len(pair)==2 and min(float(v) for _,v in pair)>.58 and pair[0][0]==pair[1][0]:
                return normalize_text(pair[0][0])
            return ""
        if not count:
            count=agreed(reads[:2])
        if not re.fullmatch(r"\d{2} \d{2} \d{2}",timer):
            timer=agreed(reads[2:])
    if not count.isdigit() or not 20<=int(count)<=300 or label(984,577).replace(" ","")!="HUANLUYEN":
        return
    n=int(count)
    # Different tier-1 troop panels use either 15s or 12.5s per unit.  Verify
    # the displayed timer against those exact rates instead of special-casing
    # only a few observed batch sizes.
    timers=set()
    for t in (n*15,n*25//2):
        timers.add(f"{t//3600:02} {t//60%60:02} {t%60:02}")
    if timer not in timers:
        return
    costs=[]
    for x in (773,946):
        price=label(x,482)
        if not re.fullmatch(r"\d{1,2} \dK",price):
            return
        costs.append(int(price[:-1].replace(" ",""))*100)
    if sorted(costs) in ([40*n,60*n],[50*n,50*n]):
        return max(costs)

def affordable(bot,items,cost,im=None):
    reserve=0
    ok=enough(items,cost,reserve)
    if not ok and im is not None and reserve==0:
        from dataclasses import replace
        verified=[]
        for i in items:
            if i.cy<40 and .5<i.score<=.65 and min(abs(i.cx-x) for x in (847,971))<12:
                crop=im[6:38,i.cx-37:i.cx+37]
                labels=read_text(cv2.resize(crop,None,fx=3,fy=3))
                if len(labels)==1 and labels[0].score>.7 and labels[0].norm==i.norm:
                    i=replace(i,score=labels[0].score)
            verified.append(i)
        ok=enough(verified,cost,reserve)
    if not ok:
        bot.log("Queue: stock unreadable or insufficient for %d",cost)
    return ok

def resource_pair(items):
    values=[]
    for x in (847,970):
        hits=[i.norm for i in items if i.cy<40 and abs(i.cx-x)<25 and i.score>.6]
        if len(hits)!=1:
            return
        text=hits[0].replace(" ","")
        if re.fullmatch(r"\d{3,4}K",text):
            values.append(int(text[:-1])*100)
        elif re.fullmatch(r"\d{4,6}",text):
            values.append(int(text))
        else:
            return
    return tuple(values)

def training_confirmed(before,after,cost):
    if not before or not after:
        return False
    spent=sorted(a-b for a,b in zip(before,after))
    return spent[0]>0 and abs(spent[1]-cost)<=100 and spent[0]>=cost*.6-100

def launch_training(bot,p,verify,items,cost):
    from .recovery import review_error
    before=resource_pair(items)
    for attempt in range(2):
        sent=checked_tap(bot,p,verify)
        after=frame(bot,p)
        for _ in range(3):
            if city_visible(after) or bot.stop_requested():
                break
            bot.sleep(.45)
            after=frame(bot,p)
        if city_visible(after):
            for _ in range(2):
                if training_confirmed(before,resource_pair(read_text(after)),cost):
                    bot.log("Huấn luyện · đã về thành và xác nhận trừ tài nguyên.")
                    return True
                bot.sleep(.6)
                after=frame(bot,p)
                if not city_visible(after):
                    break
            review_error(bot,"training cost unverified",after)
            return False
        if not attempt and verify(after):
            bot.log("Huấn luyện · bảng và tài nguyên chưa đổi, kiểm tra lại nút.")
            bot.sleep(.6)
            continue
        review_error(bot,"training click unchanged" if sent else "training click missed",after)
        return False
    return False

def start(bot,p):
    im=frame(bot,p)
    choice=train(im)
    if not choice and not panel_close(im):
        return False
    items=read_text(im)
    if not choice:
        cost=batch_cost(im,items)
        if not cost:
            bot.log("Huấn luyện · đọc lại số quân, thời gian và chi phí.")
            im=frame(bot,p)
            if not panel_close(im):
                return False
            items=read_text(im)
            cost=batch_cost(im,items)
            if not cost:
                from .recovery import review_error
                review_error(bot,"training unreadable batch",im)
                return False
        if not affordable(bot,items,cost,im):
            return False
        def verify(i):
            if panel_close(i) and same_stock(im,i) and all(cv2.absdiff(im[y:b,x:r],i[y:b,x:r]).mean()<2
                    for x,y,r,b in ((480,65,820,105),(1000,400,1055,440),(700,460,1000,504),(894,565,1071,619))):
                return "train_timed",983,578
        return launch_training(bot,p,verify,items,cost)
    cost=2500 if choice[0]=="infantry50" else 1200
    if not affordable(bot,items,cost,im):
        return False
    def fixed(i):
        if train(i)==choice and same_stock(im,i):
            return choice
    return launch_training(bot,p,fixed,items,cost)

def same_stock(a,b):
    return cv2.absdiff(a[11:34,805:1011],b[11:34,805:1011]).mean()<2

def irrigation(im):
    from .academy import _tree
    if _tree(im) and same(im,"research6",(485,272,705,349)) and same(im,"research6",(622,331,650,347)) and same(im,"research6",(580,335,598,340)):
        return "irrigation",522,306

def research(im):
    if all(same(im,"irrigation6",box) for box in ((572,66,715,106),(324,245,468,385),(904,505,1061,561),(645,175,810,212))):
        if cv2.absdiff(im[405:438,718:1007],sample("irrigation6")[405:438,718:1007]).mean()<2:
            return "irrigation_1",980,525

def close_irrigation(im):
    if all(same(im,"irrigation6",box) for box in ((572,66,715,106),(324,245,468,385),(1074,62,1109,101))):
        return "close_irrigation",1091,82

def study(bot,p):
    from .academy import _bubble,_tree,_close_tree,_economy_tab
    checked_tap(bot,p,finished_saw)
    if getattr(bot,"sword_priority",False) is True:
        return "skip"
    im=frame(bot,p)
    if close_irrigation(im) and not research(im):
        checked_tap(bot,p,close_irrigation)
        checked_tap(bot,p,_close_tree)
        return "skip"
    if not research(im):
        if not _tree(im) and not _economy_tab(im) and not checked_tap(bot,p,_bubble):
            return "skip"
        im=frame(bot,p)
        if _economy_tab(im) and not checked_tap(bot,p,_economy_tab):
            return "skip"
        if not checked_tap(bot,p,irrigation):
            from .academy import _choose,run
            if _choose(frame(bot,p)) and affordable(bot,read_text(frame(bot,p)),5000):
                return run(bot,p)
            checked_tap(bot,p,_close_tree)
            return "skip"
    im=frame(bot,p)
    started=False
    if research(im):
        if affordable(bot,read_text(im),5000):
            started=checked_tap(bot,p,lambda i:research(i) if same_stock(im,i) else None)
    if started:
        from .speedups import research as boost_research
        boost_research(bot,p)
    if not started:
        checked_tap(bot,p,close_irrigation)
    checked_tap(bot,p,_close_tree)
    return "irrigation" if started else "skip"

def idle(im,kind):
    def camp_point(x,y):
        # Stable and range roofs share orange tiles.  During an idle-marker
        # animation the generic stable templates can land on the range at
        # nearly the same coordinates.  A positively identified range at the
        # candidate location takes precedence over that ambiguous match.
        if kind=="stable":
            other=idle(im,"range")
            if other and abs(other[1]-x)<100 and abs(other[2]-y)<100:
                return None
        return kind,x,y
    if not city_visible(im):
        return
    if kind in ("stable","infantry","range"):
        tpl=sample("m2_idle_"+kind)
        if tpl is not None:
            _,peak,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
            if peak>.87 and 140<x<1120 and 42<y<535:
                # The template includes the sleeping bubble below the roof.
                # Tap the building centre, not the lower edge occupied by
                # troops/animation (training-select reports on both devices).
                return camp_point(x+62,y+59)
    if kind=="siege":
        _,peak,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im,sample("siegeIdle8"),cv2.TM_CCOEFF_NORMED))
        if peak>.95 and 150<x<1150 and 50<y<525:
            return kind,x+27,y+24
        tpl=sample("notice_trainSiege")[145:243,574:706]
        _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
        if peak>.87 and 150<a<1060 and 45<b<505:
            return kind,a+66,b+116
        return
    if kind in ("range","stable","infantry"):
        if kind in ("range","infantry"):
            tpl=sample("camp19_"+kind)
            if tpl is not None:
                _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
                if peak>.86 and 150<a<1120 and 45<b<525:
                    return kind,a+54,b+95
        if kind=="infantry":
            tpl=sample("camp19_barracks")
            if tpl is not None:
                _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
                if peak>.86 and 150<a<1120 and 45<b<525:
                    return kind,a+54,b+95
        ref=sample("sleep8_"+kind)
        _,score,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,ref,cv2.TM_CCOEFF_NORMED))
        if score>.89 and 150<a<1130 and 50<b<490:
            return camp_point(a+50,b+25)
    if kind in ("stable","infantry"):
        x,y={"stable":(97,67),"infantry":(213,174)}[kind]
        # Include the sleeping marker as well as the roof.
        tpl=sample("camps7_idle")[y-49:y+22,x-54:x+54]
        _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
        if peak>.80 and 150<a<1172 and 36<b<495:
            return camp_point(a+54,b+97)
    x,y={"stable":(905,422),"range":(650,325),"infantry":(1032,538)}[kind]
    ref=sample("empty_camps")[y-39:y+37,x-67:x+65]
    _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,ref,cv2.TM_CCOEFF_NORMED))
    if peak>.78 and a>150 and 50<b<535:
        return camp_point(a+67,b+39)
    x,y={"stable":(521,235),"range":(283,126),"infantry":(640,331)}[kind]
    ref=sample("queues6")[y-39:y+37,x-67:x+65]
    _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,ref,cv2.TM_CCOEFF_NORMED))
    if peak>.84 and a>150 and b>50 and b<535:
        return camp_point(a+67,b+39)

def same_idle(im,kind,target,tolerance=40):
    """Keep a verified camp target stable across its marker animation."""
    current=idle(im,kind)
    if (target and current and target[0]==current[0] and
            abs(target[1]-current[1])<=tolerance and
            abs(target[2]-current[2])<=tolerance):
        return target

def recenter(bot,p):
    im=frame(bot,p)
    if not city_visible(im) or not same(im,"working6",(922,263,1052,574)):
        return False
    if not bot.stop_requested() and p+"/" in bot.device.foreground():
        bot.device.swipe(866,517,536,190,730)
        bot.sleep(2)
        return True
    return False

def south_view(im):
    if not city_visible(im):
        return False
    ref=sample("south6")
    for anchors,w,h in ((((520,292),(750,360)),100,78),(((280,160),(502,305)),90,65)):
        offsets=[]
        for x,y in anchors:
            _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,ref[y:y+h,x:x+w],cv2.TM_CCOEFF_NORMED))
            if peak<.83 or b<y-30:
                break
            offsets.append((a-x,b-y))
        if len(offsets)==2 and all(abs(a-b)<20 for a,b in zip(*offsets)):
            return True
    return False

def west_camp(im):
    return city_visible(im) and cv2.matchTemplate(im[158:382,490:773],sample("westcamp8"),cv2.TM_CCOEFF_NORMED).max()>.91

def center_camps(bot,p):
    im=frame(bot,p)
    if (west_camp(im) and not idle(im,"siege")
            and not ready(im) and west_camp(frame(bot,p)) and not bot.stop_requested()
            and p+"/" in bot.device.foreground()):
        bot.device.swipe(720,298,366,479,750)
        bot.sleep(1)
        return True
    if south_view(im) and not bot.stop_requested() and p+"/" in bot.device.foreground():
        bot.device.swipe(382,259,352,598,950)
        bot.sleep(1.5)
        return True
    if city_visible(im):
        arrow=sample("mine_busy4")[389:414,572:597]
        _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im,arrow,cv2.TM_CCOEFF_NORMED))
        if score>.90 and 830<x<1100 and 295<y<575 and not bot.stop_requested() and p+"/" in bot.device.foreground():
            bot.device.swipe(420,201,310,201+int((805-y)*.89),850)
            bot.sleep(2)
            return True
    if city_visible(im) and same(im,"ready_all",(380,143,521,264)):
        if not bot.stop_requested() and p+"/" in bot.device.foreground():
            bot.device.swipe(326,324,326,561,820)
            bot.sleep(2)
            return True
    if city_visible(im) and same(im,"camp_wall",(1000,250,1100,520)):
        if not bot.stop_requested() and p+"/" in bot.device.foreground():
            bot.device.swipe(1048,322,1048,511,790)
            bot.sleep(2)
            return True
    return False

def menu(im):
    tpl=sample("notice_siegedone")[370:430,736:806]
    _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
    if peak>.965 and 140<a<1205 and 150<b<590:
        return "train_menu",a+35,b+30
    for key,x,y in (("horse6",661,380),("range6",413,385),("train6",775,487)):
        tpl=sample(key)[y-31:y+31,x-32:x+32]
        _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
        if peak>.965 and 140<a<1215 and 150<b<590:
            return "train_menu",a+32,b+31
    # With the range selected, its animated idle marker can remain visible
    # over the building while the bottom action bar is already open. Anchor
    # the fixed training action to the selected-building title and blue icon.
    if city_visible(im):
        labels=read_text(im)
        title=any(i.score>=.7 and i.norm.replace(" ","")=="TRUONGBAN" and
                  540<i.cx<700 and 315<i.cy<365 for i in labels)
        level=any(i.score>=.65 and i.norm.replace(" ","").startswith("CAPDO") and
                  560<i.cx<690 and 355<i.cy<395 for i in labels)
        blue=cv2.countNonZero(cv2.inRange(im[570:670,690:810],(120,80,0),(255,230,170)))
        if title and level and blue>900:
            return "train_menu",752,617

def panel_close(im):
    if train(im) and same(im,"horse_train6",(1080,65,1115,98)):
        return "leave_training",1098,82
    if any(same(im,k,(479,67,816,102)) and same(im,k,(1080,65,1115,98))
           for k in ("horse_train6","archer_train6","infantry50","notice_trainSiege1")):
        return "leave_training",1098,82
    labels=read_text(im)
    if (any(i.score>=.65 and i.norm.replace(" ","")=="HUANLUYENQUANBAOVAY" and
            500<i.cx<790 and 65<i.cy<105 for i in labels) and
            any(i.score>=.65 and i.norm.replace(" ","")=="XEDUCTHANH" and
            590<i.cx<760 and 260<i.cy<310 for i in labels)):
        return "leave_training",1098,82

def ready(im):
    if not city_visible(im):
        return
    _,peak,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,sample("siegeCity8"),cv2.TM_CCOEFF_NORMED))
    if peak>.95 and 150<a<1150 and 50<b<525:
        return "collect_siege",a+27,b+24
    for name,key,x,y in (("range","troop_ready",650,269),("stable","troop_ready",907,366),
                         ("infantry","ready_all",1000,211),("irrigation","ready_all",1056,449)):
        ref=sample(key)[y-24:y+24,x-23:x+23]
        _,score,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(im,ref,cv2.TM_CCOEFF_NORMED))
        if score>.81 and 180<a<1140 and 55<b<555:
            return "collect_"+name,a+23,b+24

def cycle(bot,p,*,check_study=True):
    from .auto import return_city
    from .recovery import recover,review_error
    from .hall_goal import green,clear_selection
    if tutorial(frame(bot,p)):
        checked_tap(bot,p,tutorial)
    for _ in range(4):
        if not checked_tap(bot,p,ready):
            break
    im=frame(bot,p)
    camp=idle(im,"infantry")
    if camp and camp[1]>1120 and not bot.stop_requested() and p+"/" in bot.device.foreground():
        bot.device.swipe(673,371,459,249,850)
        bot.sleep(1.5)
    elif camp and camp[2]>428 and not bot.stop_requested() and p+"/" in bot.device.foreground():
        bot.device.swipe(310,340,310,177,820)
        bot.sleep(2)
    from .training import camp_order
    for kind in camp_order(bot):
        if bot.stop_requested():
            return "stopped"
        im=frame(bot,p)
        if kind!="selected":
            if not city_visible(im):
                break
            if not idle(im,kind):
                continue
            target=idle(im,kind)
            verify=lambda i:same_idle(i,kind,target)
            if not checked_tap(bot,p,verify,ready=lambda i:menu(i) or panel_close(i),initial=im):
                current=frame(bot,p)
                if not (menu(current) or panel_close(current)):
                    # Idle markers animate and can disappear between the two reads.
                    if city_visible(current) and not idle(current,kind):
                        bot.sleep(.3)
                        current=frame(bot,p)
                        if city_visible(current) and not idle(current,kind):
                            bot.log("Kiểm tra lại trại %s · dấu rảnh đã biến mất.",kind)
                            continue
                    if not (menu(current) or panel_close(current)):
                        target=idle(current,kind)
                        verify=lambda i:same_idle(i,kind,target)
                        if not target or not checked_tap(bot,p,verify,ready=lambda i:menu(i) or panel_close(i),initial=current):
                            review_error(bot,"training select "+kind,frame(bot,p))
                            continue
            im=frame(bot,p)
        if not train(im) and not panel_close(im):
            if not checked_tap(bot,p,menu,ready=panel_close):
                if kind!="selected" and not panel_close(frame(bot,p)):
                    review_error(bot,"training menu "+kind,frame(bot,p))
                if green(frame(bot,p)):
                    checked_tap(bot,p,clear_selection)
                if not panel_close(frame(bot,p)):
                    continue
        if not start(bot,p):
            checked_tap(bot,p,panel_close)
        recover(bot,p)
        if green(frame(bot,p)):
            checked_tap(bot,p,clear_selection)
    if check_study and city_visible(frame(bot,p)) and affordable(bot,read_text(frame(bot,p)),5000):
        bot.log("Học viện · %s",study(bot,p))
    return "city" if return_city(bot,p) else "check screen"

def focus_city(bot,p):
    im=frame(bot,p)
    if city_visible(im) and same(im,"wall_outer",(554,72,648,288)):
        if not bot.stop_requested() and p+"/" in bot.device.foreground():
            bot.device.swipe(441,394,969,462,820)
            bot.sleep(2)
            return True
    return False
