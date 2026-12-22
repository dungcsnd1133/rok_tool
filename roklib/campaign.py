"""Bounded campaign sessions. Only count battles started in this session."""
from time import monotonic
from .bot import BotStopped

def advisor_story(im):
    from .auto import same
    # The advisor tag and dialogue border move together, independently of
    # the story text, character animation, and page behind the dialogue.
    import cv2
    from .auto import sample
    ref=sample("advisor_vip")
    if ref is not None and im.shape==ref.shape:
        _,peak,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im[400:550,120:405],ref[465:511,188:328],cv2.TM_CCOEFF_NORMED))
        dx,dy=x+120-188,y+400-465
        if peak>.93 and abs(dx)<36 and abs(dy)<36:
            if all(cv2.absdiff(im[t+dy:b+dy,l+dx:r+dx],ref[t:b,l:r]).mean()<10
                   for l,t,r,b in ((1078,538,1099,637),(265,671,443,688),(487,501,920,526))):
                return "advisor_story_next",970,657
    if all(same(im,"advisor_sword25",b) for b in
           ((180,475,337,516),(1150,28,1244,68),(1079,548,1090,644),(197,648,315,689))):
        return "advisor_story_next",970,657
    if all(same(im,"advisor_stage40",b) for b in
           ((179,469,314,521),(183,646,248,690),(1074,519,1091,636),(1138,30,1235,69))):
        return "advisor_story_next",970,657

def sarka_tutorial(im):
    from .auto import same
    if all(same(im,"notice_recent2",box) for box in (
            (910,478,1094,517),(1152,35,1255,67),(206,565,695,637))):
        return "skip_stage6_dialog",1206,49
    if all(same(im,"sarka_formation4",box) for box in (
            (285,465,397,504),(287,577,730,624),(1120,639,1175,687))):
        return "sarka_deploy_tip",1140,665

def quick_deploy(im):
    import cv2
    from .auto import sample
    if im.shape[:2]!=(720,1280):
        return
    panel=im[605:665,431:612]
    ref=sample("deploy18")
    if ref is None:
        return
    if (max(cv2.matchTemplate(panel,r[605:665,431:612],cv2.TM_CCOEFF_NORMED).max()
            for r in (ref,sample("deploy19")) if r is not None)>.66
            and cv2.countNonZero(cv2.inRange(panel,(0,115,195),(130,255,255)))>5700
            and cv2.countNonZero(cv2.inRange(im[610:662,670:840],(170,95,0),(255,255,150)))>4000):
        return "quick_deploy",521,635


def active_battle(im):
    """Read-only guard for the game automatically advancing to the next stage."""
    import cv2
    from .auto import sample
    if im.shape[:2]!=(720,1280):
        return False
    ref=sample("battle18")
    if ref is None:
        return False
    for x,y,r,b,threshold in ((9,8,69,68,.85),(1181,618,1247,681,.83),(596,7,681,85,.42)):
        score=cv2.matchTemplate(im[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED)[0,0]
        if not score>=threshold:
            return False
    return True

def battle_control(im):
    from .auto import same
    if same(im,"m2battle7",(507,536,1141,575)) and same(im,"m2battle7",(1195,541,1233,574)):
        return "lightning_tutorial",1214,556
    if not same(im,"battle18",(12,12,59,58)):
        return
    bolt=(1190,534,1239,581)
    if same(im,"battle18",bolt):
        return "lightning_on",1214,556
    if same(im,"bolt18",bolt) and same(im,"battle18",(1214,640,1231,662)) and same(im,"battle18",(1190,626,1239,675)):
        return "speed_x2",1214,650

def campaign(bot, package, limit, execute, timeout=900):
    if limit not in (1, 3, 5):
        raise ValueError("Invalid campaign limit")
    end = monotonic()+timeout
    started = won = lost = streak = 0
    waiting = False
    last = None
    repeats=0
    applied=set()
    deploy_attempts=0
    menu_attempted=False
    guide_count=0
    while monotonic() < end:
        if bot.stop_requested() or package+"/" not in bot.device.foreground():
            return "stopped"
        img, screen = bot.capture()
        state = screen.state
        bot.log("Chiến dịch · %s · Đã bắt đầu %d/%d","đang chiến đấu" if waiting and state=="unknown" and active_battle(img) else state,started,limit)
        if not execute:
            return "preview"
        if img.shape[:2] != (720,1280):
            return "unsupported resolution"
        if state=="unknown" and advisor_story(img):
            from .auto import checked_tap
            guide_count+=1
            if guide_count>12 or not checked_tap(bot,package,advisor_story):
                return "check screen"
            continue
        if not waiting and state=="unknown" and sarka_tutorial(img):
            from .auto import checked_tap
            guide_count+=1
            if guide_count>4:
                return "repeated screen"
            if not checked_tap(bot,package,sarka_tutorial):
                return "screen changed"
            repeats=0
            continue
        if waiting:
            if state not in ("victory","defeat"):
                target=battle_control(img)
                if target and target not in applied:
                    from .auto import checked_tap
                    if checked_tap(bot,package,lambda i:target if battle_control(i)==target else None):
                        applied.add(target)
                        continue
                if state not in ("unknown","formation"):
                    return "unexpected screen"
                bot.sleep(.7 if len(applied)<2 else 1.5)
                continue
            waiting = False
            if state == "victory":
                bot.last_campaign_won=True
                won += 1
                streak = 0
            else:
                bot.last_campaign_won=False
                lost += 1
                streak += 1
            bot.log("Kết quả · Thắng %d · Thua %d · Thua liên tiếp %d",won,lost,streak)
            if streak >= min(3,bot.max_consecutive_defeats):
                return "defeat limit"
            if started >= limit:
                if state=="victory":
                    from .military_auto import _home
                    from .auto import checked_tap
                    if _home(img):
                        checked_tap(bot,package,_home)
                return "completed"
        if state=="city" and not started and last is None and not menu_attempted:
            from .pilot2 import expand_menu,collapse_menu
            from .auto import checked_tap
            menu_attempted=True
            if expand_menu(img) and checked_tap(bot,package,expand_menu,ready=collapse_menu):
                bot.sleep(.4)
                continue
        if state=="city_menu" and not started and last is None:
            button=screen.matches.get("menu_baothu")
            check,again=bot.capture()
            fresh=again.matches.get("menu_baothu")
            if (not button or not fresh or again.state!=state or check.shape!=img.shape
                    or min(button.score,fresh.score)<.94
                    or abs(button.x-fresh.x)>4 or abs(button.y-fresh.y)>4
                    or bot.stop_requested() or package+"/" not in bot.device.foreground()):
                return "screen changed"
            bot.tap_match(fresh,2.2,"Mở chiến dịch Báo Thù")
            last=(state,screen.detail)
            continue
        if state=="unknown" and last and last[0]=="victory" and started<limit:
            if active_battle(img):
                # Automatic continuation bypasses Bot.step(formation); only
                # reset the previous result once a new battle is visible.
                bot.last_result=None
                bot.result_tapped=False
                started+=1
                waiting=True
                applied.clear()
                last=None
                repeats=0
                bot.log("Báo Thù · đã tự sang ải tiếp theo.")
                continue
            if repeats<6:
                repeats+=1
                bot.sleep(.5)
                continue
        if state=="unknown" and last and last[0] in ("campaign","city_menu") and repeats<6:
            repeats+=1
            bot.sleep(.5)
            continue
        if state not in ("campaign","formation","afk_reward","victory","defeat"):
            return "open campaign"
        if state in ("victory","defeat") and not started:
            return "open campaign"
        key = (state,screen.detail)
        if key==last:
            if state=="campaign" and repeats<4:
                repeats+=1
                bot.sleep(1)
                continue
            return "repeated screen"
        repeats=0
        last = key
        if state=="formation" and started>=limit:
            return "limit"
        check, again = bot.capture()
        if (again.state,again.detail)!=key or check.shape!=img.shape:
            return "screen changed"
        if bot.stop_requested() or package+"/" not in bot.device.foreground() or monotonic()>=end:
            return "stopped"
        if state=="formation":
            if not quick_deploy(check):
                deploy_attempts+=1
                if deploy_attempts>=4:
                    return "check deployment"
                last=None
                bot.sleep(.5)
                continue
            if not quick_deploy(img):
                return "screen changed"
            bot.tap(521,635,2,"Triển khai nhanh")
            deploy_attempts=0
            check,again=bot.capture()
            if again.state!="formation" or check.shape!=img.shape or monotonic()>=end or bot.stop_requested() or package+"/" not in bot.device.foreground():
                return "screen changed"
        try:
            step = bot.step(check,again)
        except BotStopped:
            return "stopped"
        if step.action=="formation_start":
            applied.clear()
            started += 1
            waiting = True
        elif step.action not in ("campaign_start","campaign_claim","afk_claim","victory_continue","defeat_home"):
            return "no action"
    return "timeout"
