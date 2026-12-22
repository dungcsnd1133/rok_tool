from .hammer import hammer, same, checked_tap, frame, sample
import cv2

REGIONS={
    "nextday": [[672,662,750,694],[683,594,747,653],[568,96,654,112]],
    "heroevent": [[410,632,556,663],[406,434,548,460]],
    "rewardhero": [[686,143,1050,199],[838,513,1063,556]],
    "startnow": [[969,626,1172,665],[44,376,228,413]],
    "startget": [[697,619,883,659],[327,63,925,91]],
    "freeget": [[900,201,944,241],[352,274,853,326]],
    "badge2": [[23,20,60,55],[30,582,198,630],[312,77,596,108]],
    "dailyoffer": [[1078,142,1200,177],[282,73,790,110]],
    "afterevents": [[1040,74,1080,108]],
    "calendar3": [[1093,23,1126,55],[129,13,173,46]],
    "calendar4": [[151,369,189,403]],
    "bag2": [[1092,59,1136,104],[883,589,1044,651],[164,302,206,343]],
    "afterbag": [[1121,77,1152,106],[807,654,839,684]],
    "calendar2": [[166,74,368,123]],
    "dailyofferget": [[22,20,57,56],[280,75,777,119]],
}

def matches(im,name):
    return all(same(im,"notice_"+name,box) for box in REGIONS[name])

def red_dot(im,x,y):
    return cv2.countNonZero(cv2.inRange(im[y-7:y+7,x-7:x+7],(0,0,170),(95,95,255)))>60

def shop_exit(im):
    # Alliance banners can hide the title. Match only the fixed left column.
    ref=sample("shop_sidebar")
    if ref is None or im.shape!=(720,1280,3):
        return
    if all(cv2.absdiff(im[y:b,x:r],ref[y:b,x:r]).mean()<9 for x,y,r,b in (
            (21,19,56,57),(19,104,193,174),(49,234,171,280),(29,342,194,408))):
        return "leave_shop",39,39

def extra(im):
    from .inventory import next_item
    bag=next_item(im)
    if bag:
        return bag
    if matches(im,"freeget"):
        return "close_offer",922,220
    if matches(im,"startget"):
        return "later",792,645
    if matches(im,"rewardhero"):
        return "confirm_hero",953,539
    if matches(im,"badge2") or shop_exit(im):
        if red_dot(im,208,569) and same(im,"notice_badge2",REGIONS["badge2"][1]):
            return "daily_page",110,603
        return "leave_shop",39,39
    if matches(im,"dailyoffer"):
        return "free_daily",1140,159
    if matches(im,"dailyofferget") or all(same(im,"notice_badge2",REGIONS["badge2"][n]) for n in (0,2)):
        return "leave_shop",39,39
    if matches(im,"calendar3"):
        tpl=sample("notice_calendar4")[369:403,151:189]
        _,score,_,(_,y)=cv2.minMaxLoc(cv2.matchTemplate(im[55:634,144:195],tpl,cv2.TM_CCOEFF_NORMED))
        if score>.91 and y<515:
            return "read_calendar",280,y+112
        return "leave_calendar",1110,41
    if not same(im,"novice6",(19,10,55,46)):
        return
    if matches(im,"heroevent"):
        return "login_reward",484,648
    if matches(im,"startnow"):
        return "hall_rewards",1068,646
    if matches(im,"nextday") and red_dot(im,260,82):
        return "day_milestone",716,611

def event_tab(im,seen):
    if same(im,"novice6",(19,10,55,46)):
        for y in (82,156,229,302,375):
            target=("event_tab",130,y+26)
            if red_dot(im,260,y) and target not in seen:
                return target

def badges(im):
    if not hammer(im):
        return []
    targets=[]
    for name,x,y,bx,by in (("mail",1128,670,1159,642),("events",1220,85,1248,68)):
        red=cv2.inRange(im[by-11:by+11,bx-13:bx+13],(0,0,170),(95,95,255))
        if cv2.countNonZero(red)>145 and same(im,"badges6",(x-18,y-14,x+18,y+14)):
            targets.append((name,x,y))
    if matches(im,"afterevents") and red_dot(im,1085,67):
        targets.append(("offers",1060,84))
    if red_dot(im,1164,68) and same(im,"notice_afterbag",REGIONS["afterbag"][0]):
        targets.append(("calendar",1137,88))
    if red_dot(im,854,641) and same(im,"notice_afterbag",REGIONS["afterbag"][1]):
        targets.append(("bag",824,668))
    return targets

def report_header(im):
    return all(same(im,"mail_report_header",b) for b in ((203,13,300,63),(523,21,611,58),(1212,23,1254,62)))

def mail_action(im,seen=()):
    if not same(im,"s11_mail",(1212,23,1254,62)):
        return
    if not (report_header(im) or same(im,"report6",(505,4,640,59)) or same(im,"s11_mail",(510,15,620,64))):
        return
    if same(im,"s11_mail",(37,647,205,679)):
        return "mail_rewards",112,665
    for label,x,bx in (("report_mail",252,320),("alliance_mail",410,477),("system_mail",570,636)):
        if (label,x,40) in seen:
            continue
        if cv2.countNonZero(cv2.inRange(im[5:29,bx-12:bx+12],(0,0,170),(95,95,255)))>145:
            return label,x,40
    if ("system_mail",570,40) not in seen and same(im,"report6",(505,4,640,59)):
        return "system_mail",570,40
    return "close_mail",1232,44

def reward_overlay(im):
    if same(im,"chestwin6",(455,122,820,168)):
        return "dismiss_rewards",640,620
    if same(im,"stone_reward6",(582,118,702,155)) and same(im,"stone_reward6",(530,505,758,557)):
        return "accept_mail_reward",645,530

def notice(im):
    more=extra(im)
    if more:
        return more
    if same(im,"courage10",(749,56,1177,105)) and same(im,"courage10",(1120,302,1235,347)):
        return "courage_reward",1178,324
    if same(im,"stone_reward6",(582,118,702,155)) and same(im,"stone_reward6",(530,505,758,557)):
        return "accept_mail_reward",645,530
    mail=mail_action(im)
    if mail:
        return mail
    if same(im,"startwin6",(459,58,820,99)) and same(im,"startwin6",(521,609,715,660)):
        return "confirm_rewards",620,635
    if same(im,"start6",(27,377,230,409)) and same(im,"start6",(960,624,1178,667)):
        return "hall_rewards",1068,646
    if same(im,"claimed6",(510,270,734,327)) and same(im,"claimed6",(28,369,271,413)):
        return "new_start",132,390
    if not same(im,"claimed6",(510,270,734,327)) and same(im,"explorer6",(326,60,720,108)) and same(im,"explorer6",(322,258,454,346)) and same(im,"explorer6",(993,630,1160,675)):
        return "free_track",1080,650
    if same(im,"novice6",(78,5,347,45)) and same(im,"novice6",(19,10,55,46)):
        for y in (168,267,365,464):
            ref=sample("novice6")
            if cv2.absdiff(im[y-20:y+20,1130:1232],ref[148:188,1130:1232]).mean()<10:
                return "event_reward",1180,y
        if same(im,"novice6",(559,65,644,109)) and same(im,"novice6",(35,154,269,191)):
            return "explorer",134,175
    if same(im,"chestwin6",(455,122,820,168)):
        return "dismiss_rewards",640,620
    if same(im,"novice6",(78,5,347,45)) and same(im,"novice6",(19,10,55,46)):
        return "leave_event",37,29
    return next(iter(badges(im)),None)

def _empty_free_track(im):
    if notice(im) != ("free_track",1080,650) or not exit_event(im):
        return False
    ref = sample("explorer_empty_toast")
    if ref is None or ref.shape != (30,299,3):
        return False

    # Text edges survive the toast fade. Require the whole phrase, not just its prefix.
    def edges(region):
        return cv2.Laplacian(cv2.cvtColor(region,cv2.COLOR_BGR2GRAY),cv2.CV_32F,ksize=3)
    actual, expected = edges(im[335:365,491:790]), edges(ref)
    return all(cv2.matchTemplate(actual[:,a:b],expected[:,a:b],cv2.TM_CCOEFF_NORMED).item() > .90
               for a,b in ((0,100),(100,200),(200,299)))


def calendar_exit(im):
    if matches(im,"calendar3"):
        return "leave_calendar",1110,41

def calendar_closed(im):
    from .work import city_visible
    return not calendar_exit(im) and (hammer(im) or city_visible(im))

def exit_event(im):
    if calendar_exit(im):
        return calendar_exit(im)
    if same(im,"courage10",(749,56,1177,105)) and same(im,"courage10",(19,10,55,46)):
        return "leave_event",37,29
    if same(im,"explorer4",(22,155,229,188)) and same(im,"explorer4",(78,5,347,45)) and same(im,"explorer4",(19,10,55,46)):
        return "leave_event",37,29
    if same(im,"novice6",(78,5,347,45)) and same(im,"novice6",(19,10,55,46)):
        return "leave_event",37,29

def run(bot,p,entry=None):
    seen=set()
    for _ in range(18):
        def resolve(im):
            if entry and entry[0]=="bag":
                from .inventory import next_item
                return next_item(im,seen)
            action=notice(im)
            if action and action in seen and action[0] in ("report_mail","alliance_mail","system_mail"):
                return mail_action(im,seen)
            if entry and entry[0]=="events" and (not action or action[0]=="leave_event" or action in seen):
                tab=event_tab(im,seen)
                if tab:
                    return tab
                if same(im,"novice6",(19,10,55,46)) and same(im,"novice6",(101,18,306,38)):
                    return "leave_event",37,29
                return exit_event(im)
            return action
        target=entry if entry and not seen else resolve(frame(bot,p))
        if not target and seen:
            for _ in range(3):
                bot.sleep(.2)
                target=resolve(frame(bot,p))
                if target:
                    break
        if not target or (target in seen and target[0] not in ("mail_rewards","accept_mail_reward","event_reward","dismiss_rewards")):
            break
        if seen and target[0] in ("mail","events","bag","offers","calendar"):
            break
        empty_track = False
        def identify(im):
            if target[0] in ("mail","events","offers","calendar","bag"):
                return target if target in badges(im) else None
            if target[0]=="free_track" and _empty_free_track(im):
                return None
            return target if resolve(im)==target else None
        def ready(im):
            nonlocal empty_track
            if target[0]=="free_track" and _empty_free_track(im):
                empty_track = True
                return True
            if entry and entry[0]=="bag":
                from .inventory import close_bag
                if target[0]=="bag":
                    return bool(close_bag(im))
                if target[0]=="leave_bag":
                    return not close_bag(im)
                return resolve(im)!=target
            if target[0]=="leave_calendar":
                return calendar_closed(im)
            return hammer(im) if target[0] in ("close_mail","leave_event","leave_shop") else (notice(im) not in (None,target))
        if not checked_tap(bot,p,identify,ready=ready):
            break
        if empty_track:
            bot.log("free_track: Không có phần thưởng nào")
            break
        seen.add(target)
        if target[0]=="preview_item":
            bot.log("Túi đồ · Đã xem %d vật phẩm mới trên trang.",sum(k=="preview_item" for k,_,_ in seen))
        if target[0] in ("leave_event","close_mail","leave_calendar","leave_shop","leave_bag"):
            return
    if entry and entry[0]=="offers":
        checked_tap(bot,p,shop_exit,ready=hammer)
        return
    if entry and entry[0]=="bag":
        checked_tap(bot,p,lambda i:("leave_bag",1114,82) if same(i,"notice_bag2",REGIONS["bag2"][0]) else None)
        return
    if entry and entry[0]=="calendar":
        checked_tap(bot,p,calendar_exit,ready=calendar_closed)
        return
    checked_tap(bot,p,exit_event)
