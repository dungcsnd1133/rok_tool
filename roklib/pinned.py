import time
import cv2
from .auto import sample,checked_tap,frame
from . import guided
from .hammer import close_quests
from .work import city_visible

def identify(i):
    if close_quests(i)!=("close_quests",1091,82):
        return
    for key in ("barb4","heal_one"):
        if cv2.matchTemplate(i[170:218,319:662],sample(key),cv2.TM_CCOEFF_NORMED).item()>.96:
            return key

def locate(i,key,dx,dy,minscore=.94):
    t=sample(key)
    _,s,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(i,t,cv2.TM_CCOEFF_NORMED))
    if s>minscore:
        return key,x+dx,y+dy

def world(i):
    if cv2.matchTemplate(i[610:710,:120],sample("barb_pin"),cv2.TM_CCOEFF_NORMED).max()>.82:
        return "barb_world",60,654

def search(i):
    for n in (3,4):
        key="barb_search"+str(n)
        if cv2.matchTemplate(i[327:518,109:425],sample(key),cv2.TM_CCOEFF_NORMED).item()>.96:
            return key,267,487

def enemy(i):
    for n in (4,3):
        hit=locate(i,"barb_target"+str(n),198,366,.91)
        if hit:
            _,x,y=hit
            if cv2.countNonZero(cv2.inRange(i[y-20:y+20,x-76:x+76],(0,0,145),(135,145,255)))>2700:
                return hit
    return locate(i,"barb_need3",159,61)

def run(bot,p,kind):
    if bot.dry_run or bot.stop_requested():
        return False
    def go(i):
        if identify(i)==kind and cv2.matchTemplate(i[219:251,945:1060],sample("feather_quest")[219:251,945:1060],cv2.TM_CCOEFF_NORMED).item()>.94:
            return kind,1002,235
    if not checked_tap(bot,p,go,ready=lambda i:world(i) if kind=="barb4" else city_visible(i)):
        return False
    if kind=="heal_one":
        from .care import maintain
        bot.sleep(1)
        maintain(bot,p)
        return True
    if not checked_tap(bot,p,world,ready=search):
        return False
    for _ in range(2):
        if not checked_tap(bot,p,search,ready=enemy):
            return False
        bot.sleep(1)
        target=enemy(frame(bot,p))
        if not target:
            return False
        if target[0]=="barb_need3":
            if not checked_tap(bot,p,lambda i:target if enemy(i)==target else None,ready=search):
                return False
            continue
        if not checked_tap(bot,p,lambda i:target if enemy(i)==target else None,ready=guided.army):
            return False
        if not checked_tap(bot,p,guided.army,ready=guided.march):
            return False
        if not checked_tap(bot,p,guided.march,ready=guided.home):
            return False
        bot.log("Đã gửi lệnh hành quân · %s · chờ kiểm tra nhiệm vụ.",target[0])
        return checked_tap(bot,p,guided.home,ready=city_visible)
    return False
