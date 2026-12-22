"""Main quest: Gia công sắt level 1. Use only the ordinary timed research."""
import cv2
import time
from .auto import frame,checked_tap,same,sample
from .ocr import read_text
from .work import city_visible

def matches(i,key,*boxes):
    return all(same(i,key,b) for b in boxes)

def objective(i):
    from .hammer import close_quests
    if close_quests(i)!=("close_quests",1091,82):
        return
    for name in ("iron","feather"):
        ref=sample(name+"_quest")
        if cv2.matchTemplate(i[192:219,318:696],ref[192:219,318:696],cv2.TM_CCOEFF_NORMED).item()>.975:
            return name

def go(i):
    from .hammer import close_quests
    if objective(i)=="iron" and matches(i,"iron_quest",
            (316,167,691,219),(943,217,1066,252)):
        return "iron_quest",1002,235

def flask(i):
    if not same(i,"iron_academy",(553,200,718,236)):
        return
    roi=i[450:530,740:818]
    icon=sample("iron_academy")[465:516,747:806]
    if cv2.matchTemplate(roi,icon,cv2.TM_CCOEFF_NORMED).max()>.75:
        return "academy_flask",775,492

def node(i):
    if active(i):
        return
    if matches(i,"iron_tree",(573,263,704,326),(1104,57,1130,86),(30,276,100,331)):
        return "iron_node",529,281

def level_matches(i,key):
    ref=sample(key)
    return all(cv2.matchTemplate(i[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED).item()>.96
               for x,y,r,b in ((645,176,813,214),(350,524,441,554)))

def next_panel(i):
    if matches(i,"iron_next",(546,63,738,104),(310,226,480,401),(1076,65,1108,100)) and level_matches(i,"iron_next"):
        return "close_iron_level_two",1091,82

def exit_next(bot,p):
    from .academy import _research_tree
    if not checked_tap(bot,p,next_panel,ready=lambda j:_research_tree(j) or city_visible(j)):
        return False
    if not city_visible(frame(bot,p)):
        if not checked_tap(bot,p,lambda j:("leave_iron",1116,70) if _research_tree(j) else None,ready=city_visible):
            return False
    bot.iron_check=time.monotonic()+60
    bot.log("Gia công sắt đã đạt cấp 1 · đóng đề nghị cấp 2, kiểm tra lại nhiệm vụ.")
    return True

def offer(i):
    if not level_matches(i,"iron_offer"):
        return False
    return matches(i,"iron_offer",(546,63,738,104),(310,226,480,401),
                   (645,176,813,214),(350,524,441,554),(1076,65,1108,100))

def research(i):
    if not offer(i):
        return
    ref=sample("iron_offer")
    if cv2.countNonZero(cv2.inRange(i[501:565,901:1061],(175,115,0),(255,245,140)))<5500:
        return
    if any(cv2.matchTemplate(i[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED)[0,0]<limit
            for x,y,r,b,limit in ((902,502,1061,531,.74),(912,538,941,561,.85))):
        return
    return "iron_timed",982,524

def check_cost(i,items):
    from .queues import enough
    def hit(x,y,s):
        return any(abs(t.cx-x)<15 and abs(t.cy-y)<11 and t.score>.60 and (t.norm==s if s=="10 0K" else t.norm.replace(" ","")==s) for t in items)
    return (enough(items,10000,0) and hit(788,422,"10 0K") and hit(974,422,"10 0K")
            and hit(982,519,"NGHIENCUU") and any(abs(t.cx-983)<25 and 536<t.cy<560 and
            t.score>.60 and ("PHUT" in t.norm or "GIAY" in t.norm) for t in items))

def active(i):
    if not matches(i,"iron_busy",(1099,54,1132,90),(486,56,789,91)):
        return False
    # The tree can stay at its original offset while the iron timer runs.
    # Match the running icon and timer lettering independently of bar fill.
    if same(i,"iron_tree",(573,263,704,296)) and same(i,"iron_busy",(740,134,862,168)):
        ref=sample("iron_busy")
        def timer_edges(image):
            gray=cv2.cvtColor(image[140:162,488:632],cv2.COLOR_BGR2GRAY)
            return cv2.Laplacian(gray,cv2.CV_32F,ksize=3)
        if (cv2.matchTemplate(i[138:171,414:453],ref[138:171,414:453],cv2.TM_CCOEFF_NORMED).item()>.90
                and cv2.matchTemplate(timer_edges(i),timer_edges(ref),cv2.TM_CCOEFF_NORMED).item()>.85):
            return True
    if not same(i,"iron_busy",(582,216,712,248)):
        return False
    ref=sample("iron_busy")
    return all(cv2.matchTemplate(i[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED)[0,0]>.78
               for x,y,r,b in ((414,138,453,171),(503,140,608,161)))

def help_button(i):
    if active(i) and same(i,"iron_active",(740,134,862,168)):
        return "iron_alliance_help",800,151

def finish(bot,p,i):
    from .recovery import review_error
    import re
    if not active(i):
        return False
    if help_button(i):
        checked_tap(bot,p,help_button,ready=lambda j:active(j) and not help_button(j))
        i=frame(bot,p)
    from .speedups import research as boost_research
    boost_research(bot,p)
    seconds=90
    for t in read_text(i):
        if abs(t.cy-151)<14 and 520<t.cx<690 and t.score>.6:
            m=re.fullmatch(r"THOIGIANCONLAI(\d{2})([0-5]\d)([0-5]\d)",t.norm.replace(" ",""))
            if m:
                hours,mins,secs=map(int,m.groups())
                seconds=hours*3600+mins*60+secs
    bot.iron_check=time.monotonic()+max(10,min(300,seconds+2))
    bot.log("Nhiệm vụ chính · Gia công sắt 1 đang nghiên cứu, kiểm tra lại sau %d giây.",min(300,seconds+2))
    if not checked_tap(bot,p,lambda j:("leave_iron",1116,70) if matches(j,"iron_busy",(1099,54,1132,90),(486,56,789,91)) else None):
        review_error(bot,"iron panel exit",i)
        return False
    return True

def run(bot,p):
    from .queues import same_stock,resource_pair
    from .recovery import review_error
    if bot.dry_run or bot.stop_requested():
        return False
    for identify,ready in ((go,flask),(flask,node),(node,offer)):
        current=frame(bot,p)
        if active(current):
            return finish(bot,p,current)
        if not identify(current):
            continue
        if not checked_tap(bot,p,lambda j: None if active(j) else identify(j)):
            j=frame(bot,p)
            if active(j):
                return finish(bot,p,j)
            return False
        for _ in range(10):
            current=frame(bot,p)
            if active(current):
                return finish(bot,p,current)
            if next_panel(current):
                return exit_next(bot,p)
            if ready(current):
                break
            bot.sleep(.35)
        else:
            break
    for _ in range(4):
        i=frame(bot,p)
        if active(i):
            return finish(bot,p,i)
        if next_panel(i):
            return exit_next(bot,p)
        if not offer(i):
            break
        if research(i):
            items=read_text(i)
            if check_cost(i,items):
                def verify(j):
                    if same_stock(i,j) and same(j,"iron_offer",(746,407,829,436)) and same(j,"iron_offer",(912,403,941,441)):
                        return research(j)
                if checked_tap(bot,p,verify):
                    bot.iron_check=time.monotonic()+120
                    before=resource_pair(items)
                    for _ in range(5):
                        j=frame(bot,p)
                        if active(j):
                            return finish(bot,p,j)
                        if city_visible(j):
                            after=resource_pair(read_text(j))
                            if before and after and all(9800<=a-b<=10200 for a,b in zip(before,after)):
                                bot.log("Gia công sắt cấp 1 · đã trừ 10.000 lương và 10.000 gỗ.")
                                bot.iron_check=time.monotonic()+300
                                return True
                        bot.sleep(.45)
                    review_error(bot,"iron research cost unverified",j)
                    return False
        bot.sleep(.35)
    review_error(bot,"iron quest navigation or requirements",frame(bot,p))
    return False
