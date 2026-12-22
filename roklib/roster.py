"""Raise owned commanders to their current star cap using the in-game book selector."""
import cv2
import re
from .auto import checked_tap, frame, same, sample, return_city
from .commander import decide
from .ocr import read_text

def ratio(im,box):
    x,y,r,b=box
    t=read_text(cv2.resize(im[y:b,x:r],None,fx=4,fy=4))
    if len(t)==1 and t[0].score>.65 and re.fullmatch(r"\d{1,3} \d{1,3}",t[0].norm):
        return tuple(map(int,t[0].norm.split()))

def page(im):
    # The tutorial pointer periodically covers the back arrow.
    return (same(im,"roster6",(17,15,62,63)) or
            same(im,"locked6",(977,613,1127,664)) or
            same(im,"roster6",(880,275,920,306))) and cv2.matchTemplate(
        im[80:111,114:224],sample("roster6")[80:111,114:224],cv2.TM_CCOEFF_NORMED)[0,0]>.90

def slots(im):
    if not page(im):
        return []
    # Only portraits with the small gold star of an owned commander.
    points=[]
    for y in (188,326,464,602):
        for x in (73,194):
            star=im[y+27:y+48,x-50:x-26]
            if cv2.countNonZero(cv2.inRange(star,(0,138,176),(118,249,255)))>20:
                points.append((x,y))
    return points

def book(im):
    if close_book(im) and all(same(im,"xp8",box) for box in (
            (332,259,821,288),(887,270,1069,333),(218,259,307,346))):
        if cv2.countNonZero(cv2.inRange(im[294:340,322:860],(0,0,175),(100,100,255)))<20:
            return "quick_level",977,300

def level(im):
    if page(im):
        for item in read_text(im):
            if 850<item.cx<1070 and 239<item.cy<273 and item.score>.65:
                match=re.fullmatch(r"CAP\s*DO\s*(\d{1,2}) (\d{1,2})",item.norm)
                if match:
                    current,cap=map(int,match.groups())
                    if 1<=current<=cap<=60:
                        return current,cap

def xp(im):
    if page(im) and same(im,"roster6",(1189,279,1230,310)) and cv2.matchTemplate(im[271:311,876:924],sample("roster6")[275:306,880:920],cv2.TM_CCOEFF_NORMED).max()>.93:
        return "open_experience",1213,292

def close_book(im):
    if same(im,"xp8",(530,65,750,101)) and same(im,"xp8",(1086,63,1117,98)):
        return "close_book",1101,80

def badge(im,x,y):
    return cv2.countNonZero(cv2.inRange(im[y-11:y+11,x-11:x+11],(0,0,180),(100,100,255)))>100

def talent_button(im):
    if page(im) and same(im,"h1_sun",(890,590,1020,631)) and badge(im,1035,577):
        return "open_talents",957,608

def talent_page(im):
    return same(im,"h1_talbase",(1195,12,1268,52)) and (
        same(im,"h1_talbase",(1031,18,1145,45)) or same(im,"talent_ten",(1031,18,1145,45)))

def talent_exit(im):
    if talent_page(im) and same(im,"h1_talbase",(16,14,66,64)):
        return "exit_talents",40,40

def talent_plan(im):
    if talent_page(im) and same(im,"h1_talbase",(1055,636,1239,688)):
        return "recommend",1146,664
    # The recommended-plan button pulses during the first talent tutorial.
    # Its glow can invalidate the fixed pixel reference while the two-line
    # label remains stable.  Require both words in the button bounds so this
    # fallback cannot match ordinary talent-tree labels.
    if talent_page(im):
        labels=read_text(im)
        # The gold tutorial pulse crosses the upper line and can lower only
        # its OCR confidence (0.60 in the observed frame).  The page guard,
        # exact text, tight bounds and independently strong lower line keep
        # this relaxation local to the verified button.
        top=any(i.score>=.58 and i.norm.replace(" ","")=="TAINANG" and
                1080<i.cx<1215 and 625<i.cy<665 for i in labels)
        bottom=any(i.score>=.7 and i.norm.replace(" ","")=="KHUYENNGHI" and
                   1080<i.cx<1215 and 660<i.cy<700 for i in labels)
        if top and bottom:
            return "recommend",1146,664

def talent_use(im):
    if talent_page(im) and any(all(same(im,k,b) for b in ((1026,499,1235,525),(1139,671,1260,705),(1129,632,1145,649))) for k in ("h1_talfield","h1_peace")):
        return "use_plan",1200,688
    # Recommended gathering plans use commander-specific names and icons,
    # but keep the same preview card and HỦY/DÙNG controls.  Require the
    # recommendation title plus both opposing buttons inside that card.
    if talent_page(im):
        labels=read_text(im)
        title=any(i.score>=.7 and i.norm.replace(" ","").startswith("TAINANGKHUYE") and
                  1030<i.cx<1190 and 490<i.cy<530 for i in labels)
        cancel=any(i.score>=.65 and i.norm.replace(" ","")=="HUY" and
                   1020<i.cx<1100 and 670<i.cy<705 for i in labels)
        use=any(i.score>=.65 and i.norm.replace(" ","")=="DUNG" and
                1160<i.cx<1245 and 670<i.cy<705 for i in labels)
        if title and cancel and use:
            return "use_plan",1200,688

def talent_accept(im):
    for k in ("fieldconfirm","gatherconfirm","talconfirm","peaceconfirm"):
        if all(same(im,"h1_"+k,b) for b in ((586,117,699,151),(311,245,970,419),(701,482,921,532),(366,484,589,528))):
            return "apply_free_plan",815,509

def talent_recovery(im):
    """Leave an interrupted talent flow safely, never re-applying a plan.

    Cancel a free-plan confirmation or preview, then close the talent page.
    This makes recovery terminate: it never reopens the recommended plan or
    confirms the dialog again, so AUTO can continue with other city work.
    """
    cancel=talent_cancel(im)
    if cancel:
        return cancel
    if talent_page(im) and talent_use(im):
        return "cancel_preview",1061,688
    if talent_page(im) and same(im,"h1_talfield",(1004,672,1118,702)):
        return "cancel_preview",1061,688
    return talent_exit(im)


def talent_cancel(im):
    """The verified HỦY button of a free-plan confirmation dialog."""
    for k in ("fieldconfirm","gatherconfirm","talconfirm","peaceconfirm"):
        if all(same(im,"h1_"+k,b) for b in ((586,117,699,151),(311,245,970,419),(701,482,921,532),(366,484,589,528))):
            return "cancel_plan",477,506

def talents(bot,p):
    if bot.dry_run or not checked_tap(bot,p,talent_button):
        return
    if checked_tap(bot,p,talent_plan) and checked_tap(bot,p,talent_use):
        if not checked_tap(bot,p,talent_accept):
            checked_tap(bot,p,lambda i:("cancel_plan",470,510) if same(i,"h1_fieldconfirm",(366,484,589,528)) and same(i,"h1_fieldconfirm",(586,117,699,151)) else None)
    checked_tap(bot,p,lambda i:("cancel_preview",1061,688) if talent_page(i) and same(i,"h1_talfield",(1004,672,1118,702)) else None)
    checked_tap(bot,p,talent_exit)

def skill_button(im):
    if page(im) and same(im,"h1_sun",(1090,592,1221,629)) and badge(im,1238,577):
        return "skills",1158,610
    if page(im) and same(im,"skillhero6",(980,591,1126,635)) and same(im,"skillhero6",(1122,567,1140,586)):
        return "skills",1051,609

def skill_page(im):
    # The commander model and the strip at the bottom are not stable: they
    # vary by commander and the emulator can occasionally leave the latter
    # unrendered.  The close button, add-sculpture control and upgrade button
    # are stable across every supported skills capture and uniquely identify
    # this page among the reference screenshots.
    boxes=((15,16,61,62),(815,638,851,667),(893,627,1050,676))
    return any(all(same(im,key,box) for box in boxes)
               for key in ("h1_aeskill","sun_skill3"))

def skill_exit(im):
    from .skills import tutorial
    step=tutorial(im)
    if step:
        return step
    if same(im,"sarka_success",(388,125,878,163)):
        return "skill_success",641,579
    if skill_page(im):
        return "leave_skills",40,40

def finish_skills(bot,p):
    # Animation, success banner, then the stable skills screen.
    for _ in range(8):
        im=frame(bot,p)
        if page(im):
            return True
        target=skill_exit(im)
        if target and checked_tap(bot,p,lambda i:target if skill_exit(i)==target else None):
            if target[0]=="leave_skills":
                for _ in range(4):
                    if page(frame(bot,p)):
                        return True
                    bot.sleep(1)
                return False
        bot.sleep(1)
    return False

def upgrade(im):
    if not skill_page(im) or not any(same(im,k,(898,630,1048,675)) for k in ("sun_skill1","h1_aeskill")):
        return
    n=ratio(im,(728,626,816,680))
    if not n:
        n=ratio(im,(734,631,813,675))
    if n and n[0]>=n[1]>0 and n[1]<=20:
        return "own_sculptures_"+str(n[0]),974,650

def summon(im):
    if not page(im):
        return
    if not same(im,"locked6",(977,613,1127,664)):
        if not (same(im,"locked6",(971,611,995,665)) and same(im,"locked6",(1110,611,1132,665))
                and any(t.norm=="TRIEU HOI" and t.score>.7 and 990<t.cx<1110 and 620<t.cy<652 for t in read_text(im))):
            return
    n=ratio(im,(989,543,1137,584))
    if n and n[1]==10 and n[0]>=10:
        return "summon",1053,638

def welcome(im):
    if all(same(im,"welcome_dragon",b) for b in (
            (694,139,1169,198),(694,205,1201,251),(833,511,1062,564))):
        return "welcome_dragon",949,540
    from .tavern import new_hero
    if new_hero(im):
        return new_hero(im)
    if same(im,"new_centurion",(823,509,1076,565)):
        labels=read_text(im)
        if any(i.norm.endswith("RAN BONG TOI") and 95<i.cy<135 for i in labels) and any(i.norm=="XAC NHAN" and 515<i.cy<565 for i in labels):
            return "welcome_archer",949,540

def candidates(im):
    if not page(im):
        return []
    return [(i.cx,i.cy-37) for i in read_text(im) if 36<i.cx<218 and 140<i.cy<657
            and i.score>.65 and re.fullmatch(r"[1-9]\d{1,2} 10",i.norm)]

def candidate_attempts(im):
    """Bound the summon pass from the number visible before it starts."""
    return min(12,max(4,len(candidates(im))))

def excess_xp(im):
    if all(same(im,"notice_recent",box) for box in ((594,118,686,155),(696,486,929,537),(310,307,936,383))):
        return "decline_excess_xp",815,511

def raise_to_cap(bot,p):
    before=level(frame(bot,p))
    if before:
        bot.log("Chỉ huy · cấp %d/%d",*before)
    if not before or bot.dry_run or not 0<before[0]<before[1]<=60:
        return before
    opened=checked_tap(bot,p,xp,ready=lambda i:close_book(i) or book(i))
    # Retry only while a fresh frame still proves that the same commander
    # page and XP control are present; the model can extend page loading.
    if not opened:
        retry=frame(bot,p)
        if page(retry) and xp(retry):
            bot.sleep(.5)
            opened=checked_tap(bot,p,xp,ready=lambda i:close_book(i) or book(i))
    if not opened:
        from .recovery import review_error
        review_error(bot,"commander xp panel failed",frame(bot,p))
        return before
    for _ in range(before[1]-before[0]):
        old=frame(bot,p)
        if not book(old):
            if close_book(old):
                bot.log("EXP · không có gói sách đề xuất dùng được, chuyển bước.")
            break
        if not checked_tap(bot,p,book):
            from .recovery import review_error
            review_error(bot,"commander xp click failed",old)
            break
        # Level-up animation obscures the recommended books for several frames.
        bot.sleep(2.5)
        current=frame(bot,p)
        def small_overflow(i):
            if before==(9,10) and cv2.absdiff(i[284:314,789:833],sample("h1_over500")[284:314,789:833]).mean()<2 and all(same(i,"h1_over500",b) for b in ((311,275,970,387),(786,283,830,315),(365,488,590,535),(702,485,917,535))):
                return "accept_500_xp_loss",475,511
        if small_overflow(current) and checked_tap(bot,p,small_overflow):
            bot.sleep(2)
            break
        if excess_xp(current) and checked_tap(bot,p,excess_xp):
            bot.log("Bỏ qua sách vượt giới hạn kinh nghiệm.")
            break
        for _ in range(6):
            if book(current) or bot.stop_requested():
                break
            bot.sleep(.4)
            current=frame(bot,p)
        if not close_book(current):
            break
        if cv2.absdiff(current[141:167,442:472],old[141:167,442:472]).mean()<4:
            # Similar digits may change very few pixels. Verify a second frame.
            bot.sleep(.6)
            fresh=frame(bot,p)
            if not book(fresh):
                break
            if cv2.absdiff(fresh[142:165,452:470],old[142:165,452:470]).mean()<4:
                from .recovery import review_error
                review_error(bot,"commander xp unchanged",fresh)
                break
    checked_tap(bot,p,close_book)
    after=level(frame(bot,p))
    bot.log("Mục tiêu cấp %d · %s → %s",before[1],before,after)
    return after

STAR_BOXES={"starbase":[[1189,187,1243,226],[873,184,1052,227],[885,243,1010,268]],"star3":[[839,24,1102,55],[128,55,493,109],[1114,102,1198,168],[1130,203,1180,242],[508,53,668,111],[177,117,245,143],[20,20,57,57]],"star5":[[508,53,683,109],[834,603,987,646],[208,581,234,603],[262,614,291,641],[365,633,392,660],[488,633,516,660],[591,613,618,640]],"starresult":[[390,127,889,163],[495,465,781,499]],"staropen":[[194,465,321,499],[1038,637,1080,676]]}

def star_match(im,key,indices=None):
    boxes=STAR_BOXES[key]
    return all(same(im,"notice_"+key,boxes[j]) for j in (range(len(boxes)) if indices is None else indices))

def star_page(im):
    return star_match(im,"star3",(0,6))

def star_tutorial(im):
    """Advance the one-time advisor overlay shown on the first star upgrade.

    Keep this deliberately narrower than a generic advisor-dialog detector: the
    unchanged star-upgrade chrome must be visible behind the overlay and its
    title must be read in the expected part of the screen.
    """
    # The material-selection tutorial changes the lower action area between
    # pages, so the staropen button is not stable here.  The title plus these
    # five unchanged star-page regions still make this detector specific.
    if guided_stars(im):
        return
    chrome = (star_match(im,"star3",(1,3,4,6)) and
              star_match(im,"star5",(0,)))
    if chrome and any(t.score >= .75 and 820 < t.cx < 1160 and t.cy < 65 and
                      t.norm.replace(" ","") == "CHONVATTUNANGCAPDOSAO"
                      for t in read_text(im)):
        return "star_tutorial_next",1064,656

def star_stock(im):
    labels=read_text(cv2.resize(im[166:194,1168:1207],None,fx=4,fy=4))
    if len(labels)==1 and labels[0].score>=.6 and re.fullmatch(r"[1-9]\d?",labels[0].norm):
        return int(labels[0].norm)
    # On the material overlay the tiny counter can be anti-aliased badly by
    # the 4x crop even though full-frame OCR reads it cleanly.  Keep the
    # location constraint tight so unrelated resource counters cannot qualify.
    candidates=[t for t in read_text(im)
                if t.score>=.6 and 1170<=t.cx<=1198 and 170<=t.cy<=190
                and re.fullmatch(r"[1-9]\d?",t.norm)]
    if len(candidates)==1:
        return int(candidates[0].norm)

def first_star(i):
    if page(i) and all(same(i,"h1_cent",b) for b in ((1194,193,1237,224),(881,245,1001,268))) and cv2.countNonZero(cv2.inRange(i[178:197,1230:1250],(0,0,175),(100,110,255)))>55:
        return "open_stars",1214,206

def star_material(i):
    # The advisor glow covers the Auto button on the green material panel.
    if (same(i,"h1_green",(1115,102,1193,167)) and
            all(same(i,"guided_empty",box) for box in
                ((18,18,57,58),(891,26,1095,55),(133,58,254,108),(525,55,676,109),(199,519,242,569)))):
        return "green"
    if all(same(i,"guided_post",b) for b in ((18,18,57,58),(135,54,304,108),(891,26,1095,55),(1115,102,1193,167),(1050,602,1211,645))):
        return "blue"
    for name in ("green","blue","aestar"):
        if all(same(i,"h1_"+name,b) for b in ((1115,102,1193,167),(1144,202,1190,240),(1050,602,1211,645),(18,18,57,58))):
            return name

def guided_stars(i):
    if not all(same(i,"guided_six",b) for b in ((1115,102,1193,167),(18,18,57,58),(891,26,1095,55))):
        return
    if all(same(i,"guided_empty",b) for b in ((133,58,254,108),(525,55,676,109),(1045,605,1070,643),(1190,605,1220,643),(1144,202,1190,240),(199,519,242,569))):
        return "guided_select",1136,626
    slots=((199,519),(260,543),(359,561),(482,561),(582,543),(643,519))
    if all(same(i,"guided_six",b) for b in ((133,58,254,108),(525,55,676,109),(817,605,846,643),(970,605,1000,643),(1050,602,1211,645))) and all(
        same(i,"guided_six",(x,y,x+43,y+50)) for x,y in slots):
        return "guided_promote_600",900,624

def guided_success(im):
    if all(same(im,"guided_success",box) for box in ((375,120,894,170),(490,461,790,499),(487,372,594,415))):
        return "guided_success",640,644

def finish_guide(bot,p):
    for action in ("guided_select","guided_promote_600"):
        def detect(im):
            target=guided_stars(im)
            return target if target and target[0]==action else None
        if checked_tap(bot,p,detect):
            bot.sleep(1 if action=="guided_select" else 3)
            if action=="guided_promote_600":
                if checked_tap(bot,p,guided_success):
                    return
                checked_tap(bot,p,lambda im:("star_success",640,644) if same(im,"h1_blueok",(380,128,886,164)) and same(im,"h1_blueok",(500,464,780,496)) else None)

def full_recipe(i):
    if star_material(i) and all(same(i,"h1_blue5",b) for b in ((140,58,251,107),(513,56,677,110),(827,603,980,642),(213,580,229,600),(269,616,284,636),(372,638,388,654),(495,638,510,654),(597,618,612,635))):
        return "promote_verified_500",901,621

def promote_common(bot,p):
    if bot.dry_run or not checked_tap(bot,p,first_star):
        return False
    # The first visit can be covered by an advisor explanation.  It is part of
    # this verified workflow, not an unknown screen; advance it only when both
    # the tutorial title and the underlying star-page chrome match.
    # A fresh account can have more than four summonable portraits.  Stopping
    # after four left a locked portrait in slots(), which was then treated as
    # an owned commander and reported as an unreadable level.
    for _ in range(candidate_attempts(frame(bot,p))):
        if not checked_tap(bot,p,star_tutorial):
            break
    if guided_stars(frame(bot,p)):
        finish_guide(bot,p)
    i=frame(bot,p)
    kind=star_material(i)
    if kind and same(i,"h1_blue",(133,58,254,108)) and same(i,"h1_blue",(525,55,676,109)):
        stock=star_stock(i)
        if stock is None:
            from .recovery import review_error
            review_error(bot,"commander stars stock unreadable",i)
        if stock is not None and stock<5:
            bot.log("Sao · chỉ còn %d/5 tượng, bỏ qua.",stock)
        if stock and stock>=5:
            for n in range(5):
                def add(im):
                    if star_material(im)==kind and star_stock(im)==stock-n:
                        return "use_starlight",1156,140
                if not checked_tap(bot,p,add):
                    break
            else:
                if checked_tap(bot,p,full_recipe):
                    bot.sleep(3)
                    checked_tap(bot,p,lambda im:("star_success",640,644) if same(im,"h1_blueok",(380,128,886,164)) and same(im,"h1_blueok",(500,464,780,496)) else None)
    checked_tap(bot,p,lambda im:("leave_stars",40,40) if star_material(im) or star_page(im) else None)
    return True

def promote(bot,p):
    # Only the validated 1 -> 2 recipe. Never use commander sculptures.
    if bot.dry_run or not checked_tap(bot,p,lambda i:("open_stars",1215,206)
            if page(i) and star_match(i,"starbase") and same(i,"notice_starbase",(931,190,966,222)) else None):
        return
    for _ in range(3):
        if not checked_tap(bot,p,lambda i:("star_help",1060,651) if star_match(i,"staropen") and star_page(i) else None):
            break
    im=frame(bot,p)
    stock=star_stock(im) if star_match(im,"star3") and same(im,"notice_star3",(201,61,237,99)) else None
    if stock is not None and stock<5:
        bot.log("Sao · chỉ còn %d/5 tượng, bỏ qua.",stock)
    if stock and stock>=5:
        for n in range(5):
            def add(i):
                if star_match(i,"star3",(0,1,2,3,6)) and star_stock(i)==stock-n:
                    return "ordinary_purple_star",1155,148
            if not checked_tap(bot,p,add):
                break
        else:
            def commit(i):
                if star_match(i,"star3",(0,1,2,3,6)) and star_match(i,"star5"):
                    return "promote_two_stars",900,623
            if checked_tap(bot,p,commit):
                bot.sleep(3)
                if checked_tap(bot,p,lambda i:("star_success",640,645) if star_match(i,"starresult") else None):
                    bot.log("Đã nâng lên 2 sao bằng 5 Tượng Ánh Sao tím.")
    checked_tap(bot,p,lambda i:("leave_stars",40,38) if star_page(i) else None)

def improve_skills(bot,p):
    from .recovery import review_error
    if not skill_button(frame(bot,p)):
        return True
    if not checked_tap(bot,p,skill_button):
        review_error(bot,"commander skill open",frame(bot,p))
        return page(frame(bot,p))
    prior=None
    for _ in range(24):
        if bot.stop_requested():
            return False
        im=frame(bot,p)
        if same(im,"sarka_success",(388,125,878,163)):
            if not checked_tap(bot,p,lambda i:("skill_success",641,579) if same(i,"sarka_success",(388,125,878,163)) else None):
                review_error(bot,"skill reward unchanged",im)
                break
            bot.log("Kỹ năng · đã thấy thông báo nâng thành công.")
            continue
        if page(im):
            return True
        if not skill_page(im):
            bot.sleep(.4)
            continue
        action=upgrade(im)
        if not action:
            count=ratio(im,(728,626,816,680)) or ratio(im,(734,631,813,675))
            if count and count[0]<count[1]:
                bot.log("Kỹ năng · thiếu tượng riêng %d/%d, bỏ qua.",*count)
            elif count and count[0]>=count[1]>0:
                review_error(bot,"skill recipe unsupported",im)
            elif prior is not None:
                bot.log("Kỹ năng · không còn lượt nâng xác minh được.")
            break
        stock=int(action[0].rsplit("_",1)[1])
        if prior is not None and stock>=prior:
            review_error(bot,"skill sculpture count unchanged",im)
            break
        if not checked_tap(bot,p,lambda i:action if upgrade(i)==action else None):
            review_error(bot,"skill click failed",im)
            break
        prior=stock
        bot.sleep(1)
    return finish_skills(bot,p)

def develop(bot,p):
    from .recovery import review_error
    current=raise_to_cap(bot,p)
    if not page(frame(bot,p)):
        return "check book"
    if not current:
        review_error(bot,"commander level unreadable",frame(bot,p))
    if not improve_skills(bot,p):
        return "check skills"
    if current==(10,10):
        if not promote_common(bot,p):
            promote(bot,p)
        im=frame(bot,p)
        if not page(im):
            return "check stars"
        unlocked=level(im)
        if unlocked and unlocked[1]>10:
            bot.log("Sao · xác nhận đã mở giới hạn cấp %d.",unlocked[1])
            raise_to_cap(bot,p)
            if not page(frame(bot,p)):
                return "check book"
            if not improve_skills(bot,p):
                return "check skills"
        elif first_star(im):
            bot.log("Sao · chưa mở cấp mới, kiểm tra lại khi có nguyên liệu.")
    elif current and current[0]==current[1] and current[0] in (20,30,40,50):
        review_error(bot,"star recipe needed level "+str(current[0]),frame(bot,p))
    im=frame(bot,p)
    if talent_button(im):
        talents(bot,p)
        after=frame(bot,p)
        if not page(after):
            return "check roster"
        if talent_button(after):
            review_error(bot,"talents still available",after)
        else:
            bot.log("Tài năng · đã kiểm tra lại, hết thông báo điểm.")
    return None

def run(bot,p,skip=0):
    if bot.dry_run:
        return "preview"
    if not page(frame(bot,p)) and not checked_tap(bot,p,lambda i:decide(i,0)):
        return "skip"
    for _ in range(4):
        possible=candidates(frame(bot,p))
        if not possible:
            break
        x,y=possible[0]
        if not checked_tap(bot,p,lambda i:("candidate",x,y) if (x,y) in candidates(i) else None):
            break
        if not checked_tap(bot,p,summon):
            break
        bot.sleep(3)
        checked_tap(bot,p,welcome)
        if not page(frame(bot,p)):
            return "check summon"
    points=slots(frame(bot,p))
    bot.log("Đã nhận diện %d chỉ huy trên màn hình.",len(points))
    from .recovery import review_error
    for x,y in points[skip:]:
        if bot.stop_requested():
            return "stopped"
        def select(i):
            if (x,y) in slots(i):
                return "commander",x,y
        if not checked_tap(bot,p,select):
            bot.sleep(.5)
            if not checked_tap(bot,p,select):
                review_error(bot,"commander select failed",frame(bot,p))
                if not page(frame(bot,p)):
                    return "check roster"
                continue
        bot.sleep(.6)
        status=develop(bot,p)
        if status:
            return status
    if page(frame(bot,p)):
        checked_tap(bot,p,lambda i:("close_roster",41,39) if page(i) else None)
    return "city" if return_city(bot,p) else "check roster"
