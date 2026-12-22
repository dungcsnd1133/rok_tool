"""Pinned swordsman research, including Academy and iron prerequisites."""
import cv2
import re
from . import auto,iron
from .auto import checked_tap,frame,sample,same
from .ocr import read_text
from .work import city_visible
from .academy import _research_tree,stock
from .queues import same_stock

def quest(i):
    from .hammer import close_quests
    if close_quests(i)==("close_quests",1091,82) and same(i,"sword_sheet",(943,217,1066,252)):
        t=sample("sword_sheet")[192:218,320:624]
        if cv2.matchTemplate(i[192:218,320:624],t,cv2.TM_CCOEFF_NORMED).item()>.97:
            return "sword_quest",1002,235

def panel(i):
    return all(same(i,"sword_panel",b) for b in ((583,62,699,105),(325,244,469,380),(1075,65,1108,100)))

def same_button(i,x,cx,cy):
    ref=sample("sword_panel")[537:568,x-45:x+45]
    return cv2.matchTemplate(i[cy-18:cy+19,cx-49:cx+49],ref,cv2.TM_CCOEFF_NORMED).max()>.91

def dependency(i):
    if not panel(i):
        return
    for label,x in (("academy8",711),("iron3",847)):
        t=sample("sword_panel")[454:619,x-57:x+57]
        _,v,_,(a,b)=cv2.minMaxLoc(cv2.matchTemplate(i[448:630,629:1067],t,cv2.TM_CCOEFF_NORMED))
        if v>.89 and same_button(i,x,a+686,b+546):
            return label,686+a,546+b


def node(j):
 t=auto.sample("sword_tree")[265:295,619:694]
 _,v,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(j[120:623,255:1120],t,cv2.TM_CCOEFF_NORMED))
 if v>.90 and auto.same(j,"sword_tree",(1099,55,1131,89)) and auto.same(j,"sword_tree",(30,276,100,331)):
  return "sword_node",x+255-49,y+135

def inode(j):
 t=auto.sample("sword_iron_tree")[265:295,579:692]
 _,v,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(j[120:623,140:1120],t,cv2.TM_CCOEFF_NORMED))
 if v>.91 and auto.same(j,"sword_tree",(1099,55,1131,89)) and auto.same(j,"sword_tree",(30,276,100,331)):
  return "sword_iron_node",x+89,y+135

def timed2(i):
 if iron.next_panel(i) and all(auto.same(i,'iron_next',b) for b in [(727,407,824,437),(907,404,1015,437),(902,503,1060,533)]) and cv2.countNonZero(cv2.inRange(i[536:562,908:1055],(175,115,0),(255,245,140)))>1300:
  return 'iron_level2_timed',982,522


def timed(i):
    if timed2(i):
        return timed2(i)
    if not panel(i) and not iron.matches(i,"iron_next",(546,63,738,104),(310,226,480,401),(1076,65,1108,100)):
        return
    if not same(i,"iron_next",(902,503,1060,533)):
        return
    if cv2.countNonZero(cv2.inRange(i[536:562,908:1055],(175,115,0),(255,245,140)))>1300:
        return "sword_research" if panel(i) else "iron_three",982,522

def costs(i):
    target=timed(i)
    if not target:
        return
    items=read_text(i)
    levels={"iron_level2_timed":"CAPDO12","iron_three":"CAPDO23","sword_research":"CAPDO01"}
    if not any(175<t.cy<218 and t.score>.65 and t.norm.replace(" ","")==levels[target[0]] for t in items):
        return
    if not any(500<t.cy<534 and 930<t.cx<1030 and t.norm.replace(" ","")=="NGHIENCUU" and t.score>.65 for t in items):
        return
    prices=sorted((t.cx,t.norm) for t in items if 404<t.cy<443 and t.cx>650 and t.score>.6)
    if not all(re.fullmatch(r"[1-9]\d{0,2} 0K",v) for _,v in prices):
        return
    amounts=[int(v.split()[0])*1000 for _,v in prices]
    if target[0]=="sword_research" and amounts!=[200000,200000,150000]:
        return
    if target[0]=="iron_three" and (len(amounts) not in (2,3) or max(amounts)>100000):
        return
    if target[0]=="iron_level2_timed" and amounts!=[20000,20000]:
        return
    before=stock(items)
    if before and all(a>b+100 for a,b in zip(before,amounts)):
        return before,amounts

def progress(i):
    if not same(i,"iron_busy",(1099,54,1132,90)):
        return False
    # The quest arrow can obscure the heading and the middle of the timer.
    # Use the running iron badge and the help/speedup control independently.
    badge=cv2.matchTemplate(i[118:184,405:478],sample("iron_busy")[133:171,416:453],cv2.TM_CCOEFF_NORMED).max()
    if badge>.91 and any(same(i,k,(743,134,854,166)) for k in ("iron_active","iron_busy")):
        return True
    return _research_tree(i) and cv2.matchTemplate(i[136:165,486:635],sample("iron_busy")[140:161,502:618],cv2.TM_CCOEFF_NORMED).max()>.70

def leave(bot,p):
    i=frame(bot,p)
    if panel(i) or timed(i):
        if not checked_tap(bot,p,lambda j:("leave_tech",1091,82) if panel(j) or timed(j) else None,ready=_research_tree):
            return False
    if _research_tree(frame(bot,p)) or progress(frame(bot,p)):
        from .speedups import research
        research(bot,p)
        return checked_tap(bot,p,lambda j:("leave_research",1116,70) if _research_tree(j) or progress(j) else None,ready=city_visible)
    return city_visible(frame(bot,p))

def upgrading(i):
    from .speedups import timer
    if not same(i,"iron_academy",(553,200,718,236)):
        return False
    t=timer(i)
    return bool(t and abs(t[1]-616)<=12 and abs(t[2]-333)<=12)

def run(bot,p):
    from .hall_goal import green
    if bot.dry_run or bot.stop_requested():
        return "skip"
    def academy_ready(j):
        return iron.flask(j) or (getattr(bot.device,"serial",None)=="emulator-5554" and upgrading(j))

    for fn,ready in ((quest,academy_ready),(iron.flask,lambda j:node(j) or progress(j)),(node,panel)):
        if fn is node:
            bot.sleep(.7)
        if fn is node and progress(frame(bot,p)):
            bot.log("Học viện đang nghiên cứu · chờ hoàn tất trước khi nâng Học viện hoặc nghiên cứu tiếp.")
            return "busy" if leave(bot,p) else "check"
        if not checked_tap(bot,p,fn,ready=ready):
            return "check"
        if fn is quest and ready is academy_ready and getattr(bot.device,"serial",None)=="emulator-5554":
            if upgrading(frame(bot,p)):
                import time
                bot._sword_wait_until=time.monotonic()+180
                bot.log("Học viện đang nâng cấp · chuyển nhiệm vụ khác, kiểm tra lại sau 3 phút.")
                return "waiting"
    bot.sleep(.6)
    # The panel title appears before its prerequisite icons and buttons.
    step=None
    for _ in range(12):
        i=frame(bot,p)
        step=dependency(i)
        if step or timed(i):
            break
        bot.sleep(.2)
    def selected(j):
        current=dependency(j)
        if current and step and current[0]==step[0] and max(abs(a-b) for a,b in zip(current[1:],step[1:]))<=4:
            return step
    if step and step[0]=="academy8":
        if checked_tap(bot,p,selected,ready=lambda j:green(j) or city_visible(j)):
            return "academy"
        return "check"
    if step:
        if not checked_tap(bot,p,selected,ready=inode):
            return "check"
        if progress(frame(bot,p)):
            return "waiting" if leave(bot,p) else "check"
        if not checked_tap(bot,p,inode,ready=timed):
            return "check"
    i=frame(bot,p)
    proof=costs(i)
    if not proof:
        return "waiting" if leave(bot,p) else "check"
    before,amounts=proof
    def stable(j):
        if same_stock(i,j) and cv2.absdiff(i[402:443,650:1065],j[402:443,650:1065]).mean()<2 and timed(j)==timed(i):
            return timed(i)
    if not checked_tap(bot,p,stable,ready=progress):
        return "check"
    if not leave(bot,p):
        return "check"
    after=stock(read_text(frame(bot,p)))
    if after and all(abs(a-b-c)<=200 for a,b,c in zip(before,after,amounts)):
        bot.log("Kiếm sĩ · đã xác nhận nghiên cứu %s qua đồng hồ và chi phí.",timed(i)[0])
        return "started"
    return "check"
