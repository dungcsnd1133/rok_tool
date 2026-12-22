# Verified telescope flow and tutorial overlays, 1280x720.
import cv2
import time
import re
from .auto import checked_tap, frame, sample, same
from .construction import cancel_target
from .work import city_visible

def unlock(im):
    if all(same(im,"guide_sun",box) for box in
           ((263,477,421,518),(1100,519,1172,635),(270,655,1054,691))):
        return "skip_dialogue",640,654
    if all(same(im,"unlock_vn",box) for box in
           ((298,68,972,132),(165,88,273,151),(1010,90,1108,154))):
        return "skip_unlock",610,654

def range_tutorial(im):
    if not same(im,"range_tutorial",(93,469,708,507)):
        return
    ref=sample("range_tutorial")
    if cv2.matchTemplate(im[345:435,196:376],ref[367:412,245:324],cv2.TM_CCOEFF_NORMED).max()>.88:
        return "guide_range",100,391

def side(im):
    if range_tutorial(im):
        return
    if not city_visible(im):
        return
    if same(im,"scope_city4",(14,305,153,340)):
        return "scope_main",90,310
    ref=sample("scope_side")
    if all(cv2.matchTemplate(im[276:352,6:193],ref[a:b,:141],cv2.TM_CCOEFF_NORMED).max()>.78
           for a,b in ((6,25),(47,64))):
        return "scope_main",90,310

def axe(im):
    if not same(im,"scope_board",(9,10,69,68)) or not same(im,"scope_board",(521,630,688,651)):
        return
    board=sample("scope_board3")
    for label,icon in (("scope_refugee",board[307:352,339:385]),("scope_axe",board[475:520,349:395])):
        _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im[15:590,140:1140],icon,cv2.TM_CCOEFF_NORMED))
        if score>.96:
            return label,x+163,y+37
    tpl=sample("scope_board")[470:527,345:399]
    scores=cv2.matchTemplate(im[15:590,140:1140],tpl,cv2.TM_CCOEFF_NORMED)
    candidates=[]
    for _ in range(8):
        _,score,_,(x,y)=cv2.minMaxLoc(scores)
        if score<.86:
            break
        cx,cy=x+167,y+43
        # Prefer the golden guide around a verified axe, never a gold icon alone.
        hsv=cv2.cvtColor(im[max(0,cy-55):cy+55,cx-55:cx+55],cv2.COLOR_BGR2HSV)
        mask=cv2.inRange(hsv,(16,75,238),(39,255,255))
        mask[23:87,23:87]=0
        green=cv2.inRange(cv2.cvtColor(im[cy-25:cy+25,cx-25:cx+25],cv2.COLOR_BGR2HSV),(40,85,60),(85,255,255))
        if cv2.countNonZero(green)>550:
            candidates.append((cv2.countNonZero(mask),score,cx,cy))
        scores[max(0,y-40):y+41,max(0,x-40):x+41]=0
    if candidates:
        _,_,cx,cy=max(candidates)
        return "scope_axe",cx,cy

def go(im):
    tpl=sample("scope_go")[421:454,475:751]
    _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED))
    if score>.94 and x+234<=1280 and y+242<=720:
        btn=sample("scope_go")[606:663,531:709]
        if cv2.absdiff(im[y+185:y+242,x+56:x+234],btn).mean()<10:
            return "scope_go",x+145,y+215

def rescue_go(im):
    # The tutorial pointer can cover the title and the pulsing button changes
    # brightness.  Match stable pieces of the fixed popup frame, then verify
    # that its action button is still predominantly cyan.
    if im.shape[:2]!=(720,1280):
        return
    ref=sample("scope_rescue3")
    frame_boxes=((433,132,520,180),(755,150,778,500),(440,500,770,523))
    if not all(cv2.absdiff(im[y:b,x:r],ref[y:b,x:r]).mean()<10
               for x,y,r,b in frame_boxes):
        return
    hsv=cv2.cvtColor(im[437:501,515:709],cv2.COLOR_BGR2HSV)
    if cv2.countNonZero(cv2.inRange(hsv,(85,100,100),(110,255,255)))>10500:
        return "scope_rescue_go",657,468

def village(im):
    if all(same(im,"scout_intro18",b) for b in ((880,200,1027,233),(886,246,1070,417),(757,225,864,335))):
        if cv2.countNonZero(cv2.inRange(im[459:514,825:997],(165,100,0),(255,255,142)))>4200:
            return "scope_rescue",905,485
        return
    if all(same(im,"scope_village3",b) for b in ((749,243,865,330),(889,258,1036,401),(819,461,996,511))):
        return "scope_rescue",905,485

def attack(im):
    if all(same(im,"scope_wolf",b) for b in ((887,233,1107,260),(735,246,857,382),(824,454,1002,507),(618,181,661,223))):
        return "scope_barbarian",912,480
    if all(same(im,"scope_attack",box) for box in
           ((884,230,1116,266),(734,247,857,382),(824,454,1002,507),(618,181,661,223))):
        return "scope_barbarian",912,480

    step=scout_intro(im)
    if step and step[0]=="scope_barbarian":
        return step

def army(im):
    if same(im,"scope_army",(925,50,1102,99)) and cv2.countNonZero(cv2.inRange(im[118:174,924:1096],(174,110,0),(255,252,130)))>4700:
        return "scope_army",1010,146
    if same(im,"scope_army",(925,50,1102,99)) and same(im,"scope_army",(924,117,1096,173)):
        return "scope_army",1010,146

def march(im):
    if (same(im,"scope_march",(574,24,708,59)) and
            cv2.matchTemplate(im[400:612,861:987],sample("scout_intro17")[192:245,621:660],cv2.TM_CCOEFF_NORMED).max()>.85 and
            cv2.countNonZero(cv2.inRange(im[605:658,818:1041],(0,99,197),(120,235,255)))>5700):
        return "scope_march",922,624
    if all(same(im,"scope_march",box) for box in
           ((574,24,708,59),(825,602,1040,636),(997,493,1051,522),(604,491,710,519))):
        return "scope_march",922,624

def home(im):
    if same(im,"scope_attack",(31,627,91,678)):
        return "scope_home",64,652

def resolved(im):
    if all(same(im,"notice_recent_scope",box) for box in ((477,123,806,166),(371,126,462,170))):
        return "scope_reward",640,554

def finish_reward(bot,p):
    if not checked_tap(bot,p,resolved):
        return False
    bot.sleep(2)
    def level_up(i):
        if all(same(i,"scope_level3",b) for b in ((383,163,899,225),(550,493,731,528))):
            return "scope_level_reward",642,665
        if all(same(i,"notice_scope_level2",b) for b in ((552,64,710,124),(547,494,737,527))):
            return "scope_level_reward",642,665
    if level_up(frame(bot,p)):
        checked_tap(bot,p,level_up)
    return checked_tap(bot,p,lambda im:("scope_back",40,40) if same(im,"scope_board",(9,10,69,68)) else None)

def refresh_seconds(im):
    if not same(im,"scope_board",(521,630,688,651)):
        return 0
    from .ocr import read_text
    for a in read_text(cv2.resize(im[622:660,501:782],None,fx=3,fy=3)):
        m=re.fullmatch(r"LAM MOI TRONG (\d{1,2}) ([0-5]\d) ([0-5]\d)",a.norm)
        if a.score>.75 and m:
            h,mins,secs=map(int,m.groups())
            return h*3600+mins*60+secs
    return 0

def run(bot,p,*,on_board=False):
    if not on_board and time.monotonic()<getattr(bot,"scope_next",0):
        return "waiting"
    if not on_board and not checked_tap(bot,p,side):
        return "blocked"
    for identify in (axe,go,attack,army,march):
        if identify is axe and on_board and rescue_go(frame(bot,p)):
            continue
        for _ in range(9 if identify is attack else 4):
            if identify is go and rescue_go(frame(bot,p)):
                if not checked_tap(bot,p,rescue_go,
                                   ready=lambda im:village(im) or scout_intro(im)):
                    return "check screen"
                for _ in range(12):
                    im=frame(bot,p)
                    if village(im):
                        if not checked_tap(bot,p,village):
                            return "check screen"
                        break
                    intro=scout_intro(im)
                    if intro:
                        if not checked_tap(bot,p,lambda i:intro if scout_intro(i)==intro else None,
                                           ready=lambda i:village(i) or scout_intro(i)):
                            return "check screen"
                    else:
                        bot.sleep(.18)
                else:
                    return "check screen"
                bot.sleep(2)
                return "sent" if checked_tap(bot,p,home) else "check screen"
            if identify is go and resolved(frame(bot,p)):
                return "sent" if finish_reward(bot,p) else "check screen"
            if checked_tap(bot,p,identify):
                break
            bot.sleep(.18)
        else:
            if identify is axe and same(frame(bot,p),"scope_board",(9,10,69,68)):
                left=refresh_seconds(frame(bot,p))
                if left:
                    bot.scope_next=time.monotonic()+min(left+2,900)
                    bot.log("Scope refresh %ds; recheck in %ds",left,min(left+2,900))
                if checked_tap(bot,p,lambda im: ("scope_back",40,40) if same(im,"scope_board",(9,10,69,68)) else None):
                    return "blocked"
            from .recovery import review_error
            review_error(bot,"scope missing "+identify.__name__,frame(bot,p))
            return "check screen"
    for _ in range(8):
        if checked_tap(bot,p,home):
            return "sent"
        bot.sleep(.15)
    return "check screen"

def scout_intro(im):
    guide=range_tutorial(im)
    if guide:
        return guide
    # Tutorial hides the usual city controls and changes the active tab colour.
    def match(n,*boxes):
        return all(same(im,"scout_intro"+str(n),b) for b in boxes)
    if match(7,(545,139,742,170),(450,385,500,437),(688,420,728,454)) and cv2.matchTemplate(im[375:444,776:865],sample("scout_intro7")[387:425,788:850],cv2.TM_CCOEFF_NORMED).max()>.78 and not match(6,(185,468,313,509)):
        return "scout_scope",824,406
    if match(1,(33,514,81,562)):
        ref=sample("scout_intro1")[447:483,130:165]
        if cv2.matchTemplate(im[340:520,85:255],ref,cv2.TM_CCOEFF_NORMED).max()>.94:
            return "scout_hammer",59,540
    if (not cancel_target(im) and
            match(10,(901,520,1058,546),(824,672,1060,683)) and
            cv2.countNonZero(cv2.inRange(im[464:508,890:1092],(123,70,0),(255,230,90)))>3450):
        ref=sample("scout_intro10")[640:674,1052:1082]
        if cv2.matchTemplate(im[624:688,1024:1098],ref,cv2.TM_CCOEFF_NORMED).max()>.91:
            return "scout_dialog",1065,655
    rescue=village(im)
    if rescue:
        return rescue
    def score(area,ref):
        return cv2.matchTemplate(area,ref,cv2.TM_CCOEFF_NORMED).max()
    if (score(im[148:258,583:696],sample("scout_intro15")[177:213,621:660])>.87 or
        score(im[72:270,592:689],sample("scout_intro17")[192:245,621:660])>.91):
        if score(im[240:434,521:765],sample("scout_intro15")[285:377,593:679])>.55:
            return "scout_shelter",640,330
    if cv2.matchTemplate(im[455:551,75:302],sample("scout_intro23")[483:525,193:251],cv2.TM_CCOEFF_NORMED).max()>.78 and cv2.matchTemplate(im[225:275,600:684],sample("scout_intro23")[236:265,614:665],cv2.TM_CCOEFF_NORMED).max()>.90:
        return "scout_reward_menu",42,504
    if same(im,"scope_board",(9,10,69,68)) and cv2.matchTemplate(im[270:330,360:425],sample("scout_intro26")[283:310,378:405],cv2.TM_CCOEFF_NORMED).max()>.51 and same(im,"scope_board",(521,630,688,651)):
        return "scout_claim_marker",362,330
    if same(im,"scope_board",(9,10,69,68)) and same(im,"scope_board",(521,630,688,651)) and cv2.matchTemplate(im[440:557,318:421],sample("scout_intro29")[478:519,352:392],cv2.TM_CCOEFF_NORMED).max()>.76:
        return "scope_axe",372,499
    if match(30,(488,316,540,383),(477,420,573,458),(659,423,752,457),(472,488,550,524),(700,490,755,526)) and im[615:657,545:700,0].mean()>175:
        return "scope_go",623,637
    if cv2.countNonZero(cv2.inRange(im[455:504,824:1000],(0,0,150),(144,171,255)))>3200 and all(cv2.matchTemplate(
            im[y-7:t+7,x-7:r+7],sample("scout_intro32")[y:t,x:r],
            cv2.TM_CCOEFF_NORMED).max()>.92 for x,y,r,t in (
            (715,199,815,221),(894,236,1107,265),(740,253,844,370))):
        return "scope_barbarian",912,480
    if match(6,(185,468,313,509),(542,138,751,172),(763,380,873,441)):
        ref=sample("scout_intro6")[640:674,1052:1082]
        if cv2.matchTemplate(im[624:688,1024:1098],ref,cv2.TM_CCOEFF_NORMED).max()>.91:
            return "scout_advisor",1065,655
    if match(4,(540,101,600,158),(686,109,751,159),(604,264,669,319)):
        return "scout_place",718,134
    if match(3,(22,463,87,532),(152,511,381,562),(149,588,388,627),(151,540,364,570)):
        return "scout_camp",266,402
    if match(2,(19,365,90,443),(154,513,373,565),(466,514,682,568),(742,512,953,569)):
        return "scout_military",53,512
    if any(match(n,(32,515,85,565)) for n in (0,1)):
        ref=sample("scout_intro0")[413:449,162:195]
        if cv2.matchTemplate(im[353:514,87:255],ref,cv2.TM_CCOEFF_NORMED).max()>.94:
            return "scout_hammer",59,540
