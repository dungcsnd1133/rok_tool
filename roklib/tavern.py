"""Bounded chest visits. Only free chests or confirmed owned keys."""
import re
import cv2
from .auto import checked_tap,frame,same,sample
from .ocr import read_text
from .work import city_visible

def find(im):
    if not city_visible(im):
        return
    for key,x,y,w,h in [('red6',312,195,30,26),('town_roster',293,227,56,42),('night4',293,227,56,42)]:
        x,y,w,h=x*2,y*2,w*2,h*2
        ref=sample(key)[y:y+h,x:x+w]
        scores=cv2.matchTemplate(im[135:582,208:1160],ref,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(a,b)=cv2.minMaxLoc(scores)
        if peak>.96:
            return "tavern",208+a+w//2,135+b+h//2

def enter(im):
    if same(im,"m2go",(584,206,710,234)) and same(im,"m2go",(745,456,804,517)):
        return "open_tavern",773,487
    if same(im,"tavern_selected6",(581,357,736,389)) and same(im,"tavern_selected6",(763,604,828,639)):
        return "open_tavern",795,620

def room(im):
    return same(im,"silver_key",(321,100,479,138)) and same(im,"silver_key",(802,100,981,138))

def leave(im):
    if room(im) and same(im,"silver_key",(15,14,62,63)):
        return "leave_tavern",38,38

def free(im):
    if room(im):
        ref=sample("tavern_free6")[575:632,317:501]
        for x in (409,913):
            area=im[572:636,x-99:x+99]
            if cv2.minMaxLoc(cv2.matchTemplate(area,ref,cv2.TM_SQDIFF))[0]<ref.size*8**2:
                return "free_chest",x,604

def silver(im):
    if not room(im) or not same(im,"silver_key",(311,575,521,632)) or not same(im,"silver_key",(933,9,970,43)):
        return
    if any(cv2.absdiff(im[18:39,994:1012],sample(k)[18:39,994:1012]).mean()<3 for k in ("silver_key","key_count1")):
        return "silver_key",409,604
    digits=cv2.resize(im[6:50,975:1033],None,fx=4,fy=4)
    t=read_text(digits)
    if len(t)==1 and re.fullmatch("[1-9][0-9]?",t[0].norm) and t[0].score>.87:
        return "silver_key",409,604

def gold(im):
    if not room(im) or not all(same(im,"gold_owned",box) for box in ((1029,8,1074,48),(805,575,1021,632))):
        return
    if cv2.absdiff(im[14:43,1082:1124],sample("gold_owned")[14:43,1082:1124]).mean()<1:
        return "gold_key",913,604
    digits=read_text(cv2.resize(im[9:48,1076:1130],None,fx=4,fy=4))
    if len(digits)==1 and re.fullmatch("[1-9][0-9]?",digits[0].norm) and digits[0].score>.90:
        return "gold_key",913,604

def key_confirm(im):
    if all(same(im,"key_confirm15",box) for box in ((553,116,742,151),(343,291,939,315),(356,486,580,531),(714,485,915,531))):
        return "confirm_silver_all",465,511

def bulk(im):
    if all(same(im,"silver_all15",box) for box in ((122,616,330,669),(394,615,600,668),(925,8,980,48),(940,617,1145,670),(988,15,1018,40))):
        return "silver_all",1044,643

def confirm(im):
    if same(im,"chest_live3",(470,63,812,103)) and same(im,"chest_live3",(543,612,737,657)):
        return "bulk_reward",640,635
    if same(im,"silver_all15",(126,614,330,670)) and same(im,"silver_all15",(406,617,588,639)):
        return "chest_result",227,641
    if same(im,"m2confirmed",(405,621,597,662)) and same(im,"m2confirmed",(689,616,866,669)):
        return "chest_result",502,641
    if same(im,"tavern_result6",(399,616,602,668)) and same(im,"tavern_result6",(683,623,869,664)):
        return "chest_result",502,641

def epic_reveal(im):
    if im.shape[:2]!=(720,1280):
        return
    ref=sample("epic_reveal")
    def locate(area,box):
        l,t,r,b=area
        x,y,u,v=box
        score=cv2.matchTemplate(im[t:b,l:r],ref[y:v,x:u],cv2.TM_CCOEFF_NORMED)
        _,peak,_,(dx,dy)=cv2.minMaxLoc(score)
        if peak>.93:
            return l+dx+(u-x)//2,t+dy+(v-y)//2
    if not locate((1040,0,1280,120),(1102,10,1227,60)):
        return
    if not locate((620,175,835,285),(695,211,730,246)):
        return
    center=locate((680,432,1240,661),(835,512,1063,566))
    if center and im[center[1]-20,center[0]-94,0]>175:
        return ("new_epic",*center)

def new_hero(im):
    if im.shape[:2]==(720,1280):
        ref=sample("joan_intro")
        boxes=((700,147,1028,194),(700,210,1150,248),(839,515,1064,560))
        if ref is not None and all(cv2.matchTemplate(im[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED)[0,0]>.91
                                   for x,y,r,b in boxes):
            return "new_joan",949,540
    if same(im,"m2got",(697,147,850,189)) and same(im,"m2got",(837,513,1064,561)):
        return "new_sarka",949,540
    if same(im,"new_centurion",(823,509,1076,565)) and same(im,"new_centurion",(698,143,1194,196)):
        return "new_commander",949,540
    # Commander names and rarity backgrounds vary, but the reveal layout is
    # stable.  Recognize the fixed confirmation control together with a large
    # standalone commander name; requiring both avoids treating ordinary
    # confirmation dialogs as a summon result (Boudica/green reveal reports).
    labels=read_text(im)
    confirm=any(i.score>=.72 and i.norm.replace(" ","")=="XACNHAN"
                and 820<i.cx<1080 and 510<i.cy<570 for i in labels)
    name=any(i.score>=.72 and 690<i.cx<1100 and 135<i.cy<205
             and re.fullmatch(r"[A-Z]{4,20}",i.norm.replace(" ",""))
             and i.norm.replace(" ","") not in {"XACNHAN","NANGCAO"}
             for i in labels)
    if confirm and name:
        return "new_commander",949,540
    return epic_reveal(im)

def quest(im):
    from .hammer import close_quests
    if close_quests(im) and same(im,"m2quest",(317,166,672,220)) and same(im,"m2quest",(951,219,1051,251)):
        return "quest_silver_chest",1003,234

def run(bot,p,*,one_silver=False):
    if bot.dry_run:
        return "preview"
    im=frame(bot,p)
    if new_hero(im):
        if not checked_tap(bot,p,new_hero):
            return "check new hero"
        from . import roster
        # The reveal animation can keep the confirmed hero frame visible for
        # several seconds.  Wait for the roster instead of interpreting that
        # animation as a failed return to the tavern (views 31c71c7/1e68658e).
        for _ in range(12):
            bot.sleep(1)
            im=frame(bot,p)
            if roster.page(im):
                return roster.run(bot,p)
            if not new_hero(im):
                break
    if key_confirm(im) and not one_silver:
        if not checked_tap(bot,p,key_confirm):
            return "check chest reward"
        bot.sleep(3)
        im=frame(bot,p)
    if not room(im) and not confirm(im):
        if not enter(im) and not checked_tap(bot,p,find):
            return "skip"
        if not room(frame(bot,p)) and not checked_tap(bot,p,enter):
            return "check tavern"
    def available(i):
        target=free(i)
        if one_silver and target and target[1]!=409:
            return None
        return target
    opened=0
    for _ in range(80):
        if bot.stop_requested():
            return "stopped"
        im=frame(bot,p)
        if not one_silver and key_confirm(im):
            if not checked_tap(bot,p,key_confirm):
                return "check chest reward"
            bot.sleep(3)
            continue
        if not one_silver and bulk(im):
            if not checked_tap(bot,p,bulk):
                return "check chest reward"
            bot.sleep(3)
            continue
        if confirm(im):
            if not checked_tap(bot,p,confirm):
                return "check chest reward"
            continue
        if new_hero(im):
            if not checked_tap(bot,p,new_hero):
                return "check new hero"
            from . import roster
            for _ in range(12):
                bot.sleep(1)
                latest=frame(bot,p)
                if roster.page(latest):
                    return roster.run(bot,p)
                if not new_hero(latest):
                    break
            continue
        if not room(im):
            return "check chest reward"
        if one_silver and opened:
            break
        pick=available if available(im) else silver if silver(im) else gold if not one_silver and gold(im) else None
        if pick is None:
            break
        if not checked_tap(bot,p,pick):
            return "check tavern"
        opened+=1
        bot.sleep(5)
    return "city" if checked_tap(bot,p,leave) else "check tavern"
