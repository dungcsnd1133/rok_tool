import cv2
from .auto import same, sample, checked_tap, frame
from .construction import cancel_target

CARDS={"economy6":["farm","academy","alliance"],"military6":["range","hospital"]}

def tab(im,k):
    return same(im,k,(28,370,90,545))

def card(im):
    # Check the title, quoted resource cost and build time, independent of stock.
    for kind,items in (("economy6",(("millcard0","sawmill"),("tradecard","trading_post"))),
                       ("military6",(("stablecard","stable"),("hospcard","hospital")))):
        if tab(im,kind):
            for key,label in items:
                if all(same(im,"build_"+key,box) for box in (
                        (143,509,389,545),(143,591,389,637),(143,642,330,696))):
                    return label,266,425
    for kind,ref,x,label in (("economy6","hammernow",143,"mine"),
                             ("economy6","shopnow",143,"shop"),
                             ("military6","milnow",143,"siege"),
                             ("military6","milnow",438,"castle")):
        if tab(im,kind) and all(cv2.absdiff(im[y:z,143:389],sample("notice_"+ref)[y:z,x:x+246]).mean()<6
                                for y,z in ((508,545),(588,638),(664,696))):
            return label,266,425
    for k,names in CARDS.items():
        if not tab(im,k):
            continue
        for x,name in zip((266,562,858),names):
            ref=sample(k)
            if all(cv2.minMaxLoc(cv2.matchTemplate(im[y-4:z+4,135:397],ref[y:z,x-125:x+125],cv2.TM_SQDIFF))[0] < (z-y)*250*3*11**2
                   for y,z in ((512,545),(591,635),(664,696))):
                return name,266,425

def hospital_preview(im):
    ctrl=cancel_target(im)
    if not ctrl:
        return
    _,x,y=ctrl
    if not (110<x<1020 and 90<y<502):
        return
    ref=sample("hospital_preview")
    if ref is None:
        return
    # Confirm hospital cross, building and green confirmation button together.
    for l,t,r,b in ((612,81,657,117),(596,221,679,307),(690,119,748,171)):
        a=im[t+y-147:b+y-147,l+x-570:r+x-570]
        if a.shape!=ref[t:b,l:r].shape or cv2.absdiff(a,ref[t:b,l:r]).mean()>12:
            return
    return "place_hospital",x+148,y

def place(im):
    ctrl=cancel_target(im)
    if ctrl:
        _,x,y=ctrl
        area=im[y+110:y+310,x-80:x+230]
        if cv2.countNonZero(cv2.inRange(area,(0,160,0),(90,255,85)))>230:
            return "place",x+148,y

def hammer(im):
    if same(im,"city6",(43,525,75,555)) and same(im,"city6",(1215,655,1245,683)) and not cancel_target(im):
        return "hammer",59,540

def tutorial(im):
    # Placing early buildings can immediately start the shared scout/advisor
    # tutorial.  Handle it inside the build loop instead of reporting that the
    # city disappeared and waiting for the outer recovery pass.
    from .guided import scout_intro
    return scout_intro(im)

def space_tip(im):
    if cancel_target(im) and same(im,"no_space6",(205,554,1040,632)) and same(im,"no_space6",(930,472,1070,510)):
        return "space_tip",1063,657

def tree(im):
    if hammer(im) and same(im,"tree_select6",(350,74,875,143)) and same(im,"tree_select6",(581,185,700,268)):
        return "tutorial_tree_top",640,350
    if hammer(im) and same(im,"trees6",(351,74,875,143)) and same(im,"trees6",(446,269,755,368)):
        return "tutorial_tree",640,280

def store_tree(im):
    if same(im,"elm6",(540,199,735,236)) and same(im,"elm6",(530,451,605,530)) and im[467:521,690:747,0].mean()>165:
        return "store_elm",718,493

def pending_build(im):
    if hammer(im) and cv2.countNonZero(cv2.inRange(im[493:523,76:110],(0,0,170),(95,95,255)))>120:
        return "hammer",59,540

def decor_menu(im):
    return all(same(im,"build_decorbase",box) for box in (
        (26,610,89,684),(120,337,170,359),(118,675,190,701)))

def decor_action(im):
    if not decor_menu(im):
        return
    # Only visit category tabs. Never tap a decorative item or a price.
    for y in (360,447,534,621):
        if cv2.countNonZero(cv2.inRange(im[y-11:y+12,177:200],(0,0,170),(95,95,255)))>110:
            return "view_decor",155,y+32
    return "close_decor",640,170

def build(bot,p):
    done=set()
    opened=False
    for _ in range(14):
        im=frame(bot,p)
        choice=card(im)
        if store_tree(im):
            if not checked_tap(bot,p,store_tree):
                return "check elm"
            continue
        if tree(im):
            if tree(frame(bot,p)) and not bot.stop_requested() and p+"/" in bot.device.foreground():
                bot.device.swipe(640,300,640,300,1800)
                bot.sleep(1)
            if not store_tree(frame(bot,p)):
                return "check tree"
            continue
        if space_tip(im):
            if not checked_tap(bot,p,space_tip):
                return "check tutorial"
        elif tutorial(im):
            if not checked_tap(bot,p,tutorial):
                return "check tutorial"
            continue
        elif choice:
            opened=False
            if choice[0] in done:
                # Same card remained after placement. Leave the menu instead
                # of retrying a potentially duplicate construction.
                if checked_tap(bot,p,lambda i:("close_menu",640,170) if card(i)==choice else None):
                    return "menu complete"
                return "check card"
            if not checked_tap(bot,p,lambda i:choice if card(i)==choice else None,ready=cancel_target):
                bot.sleep(.8)
                if not cancel_target(frame(bot,p)):
                    return "check card"
            def verified_place(i):
                return (hospital_preview(i) if choice[0]=="hospital" else None) or place(i)
            # The checkmark may still be animating even after controls appear.
            for _ in range(5):
                if bot.stop_requested():
                    return "stopped"
                if verified_place(frame(bot,p)):
                    break
                bot.sleep(.2)
            if not checked_tap(bot,p,verified_place,ready=lambda i:not cancel_target(i)):
                if checked_tap(bot,p,cancel_target):
                    bot.log("Vị trí xây %s bị chắn, đã hủy đặt.",choice[0])
                    return "menu complete"
                return "check placement"
            done.add(choice[0])
            bot.sleep(2)
        elif tab(im,"economy6"):
            if not checked_tap(bot,p,lambda i:("military",53,512) if tab(i,"economy6") and not card(i) else None):
                return "check tab"
        elif decor_menu(im):
            action=decor_action(im)
            if not checked_tap(bot,p,lambda i:action if decor_action(i)==action else None):
                return "check menu"
            if action[0]=="close_decor":
                return "menu complete"
        elif tab(im,"military6"):
            if cv2.countNonZero(cv2.inRange(im[582:607,5:32],(0,0,170),(95,95,255)))>100:
                if checked_tap(bot,p,lambda i:("decor",53,632) if tab(i,"military6") and not card(i) else None):
                    continue
            if checked_tap(bot,p,lambda i:("close_menu",640,170) if tab(i,"military6") and not card(i) else None):
                return "menu complete"
            return "check menu"
        elif opened or not checked_tap(bot,p,hammer):
            return "check city"
        else:
            opened=True
    return "limit"

def inspect_menu(bot,p):
    if not checked_tap(bot,p,hammer):
        return False
    for k,y in (("economy6",512),("military6",630)):
        im=frame(bot,p)
        if not tab(im,k) or card(im):
            return False
        bot.log("Đã kiểm tra %s",k)
        if not checked_tap(bot,p,lambda i:("inspect",53,y) if tab(i,k) else None):
            return False
    return True

def close_decor(im):
    if same(im,"decor6",(27,600,91,687)) and same(im,"decor6",(238,504,780,641)):
        return "skip_decor",640,170

def claim(im):
    if close_quests(im)==("close_quests",1091,82) and same(im,"quest_main15",(940,214,1071,255)):
        return "claim_main",1002,233
    if same(im,"chestwin6",(455,122,820,168)):
        return "dismiss_rewards",640,620
    if close_quests(im)==("close_daily",1091,82):
        for x in (360,530,712,884,1052):
            halo=im[148:242,x-55:x+55]
            if cv2.countNonZero(cv2.inRange(halo,(115,210,220),(255,255,255)))>(650 if x==360 else 1050):
                return "daily_chest",x,198
    if same(im,"daily6",(530,62,740,105)) and same(im,"daily6",(940,320,1071,360)):
        return "claim_daily",1002,340
    if same(im,"goal_quests",(550,62,726,105)) and same(im,"goal_quests",(940,377,1071,419)):
        return "claim",1002,399

def quests(im):
    if hammer(im) and same(im,"city6",(20,220,56,260)):
        badge=im[196:222,51:79]
        if cv2.countNonZero(cv2.inRange(badge,(0,0,165),(95,95,255)))>100:
            return "quests",43,238

def close_quests(im):
    if same(im,"daily6",(530,62,740,105)) and same(im,"daily6",(1074,62,1109,101)):
        return "close_daily",1091,82
    if same(im,"goal_quests",(550,62,726,105)) and same(im,"goal_quests",(1074,62,1109,101)):
        return "close_quests",1091,82

def main_tab(im):
    if close_quests(im)==("close_daily",1091,82) and same(im,"daily6",(78,151,131,207)):
        return "main_tab",106,182

def daily_tab(im):
    if close_quests(im)==("close_quests",1091,82) and same(im,"quest_main15",(90,296,130,341)):
        return "daily_tab",107,315

def tab_pending(im,tab):
    y=265 if tab=="close_daily" else 128
    return cv2.countNonZero(cv2.inRange(im[y-11:y+12,45:69],(0,0,165),(95,95,255)))>100

def reward_scan_result(count,complete=False):
    """Preserve already verified claims when the second tab is unavailable."""
    return count if count>0 or complete else -1

def collect_rewards(bot,p):
    from .quest_loop import reward
    if bot.dry_run:
        return 0
    im=frame(bot,p)
    if not close_quests(im) and not reward(im):
        if not checked_tap(bot,p,quests,ready=close_quests):
            return 0
    seen=set()
    retries=0
    count=0
    for _ in range(32):
        im=frame(bot,p)
        action=reward(im)
        tab=close_quests(im)
        if action:
            def identify(i):
                return action if reward(i)==action else None
            def changed(i):
                if reward(i)!=action:
                    return True
                x,y=action[1:]
                return cv2.absdiff(im[y-36:y+36,220:x+45],i[y-36:y+36,220:x+45]).mean()>=3
            row_claim=action[0] in ("claim","claim_row","claim_main","claim_daily")
            def verified(i):
                if row_claim and not close_quests(i) and reward(i)!=("dismiss_rewards",640,620):
                    return False
                return changed(i)
            if not checked_tap(bot,p,identify,ready=verified,initial=im):
                if action[0]=="daily_chest" and retries<4:
                    retries+=1
                    bot.sleep(.2)
                    continue
                return -1
            retries=0
            if not row_claim:
                bot.sleep(.45)
            after=frame(bot,p)
            if action[0]=="daily_chest":
                for _ in range(10):
                    if reward(after)==("dismiss_rewards",640,620):
                        break
                    bot.sleep(.2)
                    after=frame(bot,p)
            if reward(after)==action:
                x,y=action[1:]
                def row(i):
                    return i[y-36:y+36,220:x+45]
                if cv2.absdiff(row(im),row(after)).mean()<3:
                    bot.sleep(.65)
                    after=frame(bot,p)
                    if reward(after)==action and cv2.absdiff(row(im),row(after)).mean()<3:
                        from .recovery import review_error
                        review_error(bot,"quest reward unchanged",after)
                        break
            if action[0]!="dismiss_rewards":
                count+=1
            continue
        if not tab:
            return -1
        if tab_pending(im,tab[0]):
            if retries<4:
                retries+=1
                bot.sleep(.25)
                continue
            bot.log("Thẻ %s vẫn còn chấm đỏ, sẽ kiểm tra lại.",tab[0])
            break
        retries=0
        seen.add(tab[0])
        if len(seen)==2:
            break
        switch=main_tab if tab[0]=="close_daily" else daily_tab
        if not checked_tap(bot,p,switch,ready=lambda i:close_quests(i) not in (None,tab)):
            return reward_scan_result(count)
        if close_quests(frame(bot,p)) in (None,tab):
            return reward_scan_result(count)
    if not checked_tap(bot,p,close_quests):
        return -1
    bot.log("Nhiệm vụ · %d lượt nhận có thay đổi màn hình · đã kiểm tra %d/2 thẻ.",count,len(seen))
    return reward_scan_result(count,len(seen)==2)
