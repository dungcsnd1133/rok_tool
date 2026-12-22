"""Recover only on known in-game controls and the configured emulator."""
import re
import time
from .auto import same, checked_tap, frame, LostFocus, sample
from .adb import ADBError
from .bot import BotStopped
from pathlib import Path
import os
import cv2
from .ocr import read_text

def diagnostic(bot,p):
    folder=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"RokBot"/"diagnostics"
    serial=re.sub(r"[^a-zA-Z0-9_-]","_",bot.device.serial)
    im=frame(bot,p).copy()
    im[630:,:660]=0
    try:
        folder.mkdir(parents=True,exist_ok=True)
        path=folder/(serial+"-latest.png")
        if cv2.imwrite(str(path),im):
            bot.log("Đã lưu ảnh lỗi tại %s",path)
    except (OSError,cv2.error):
        bot.log("Không lưu được ảnh lỗi.")

def invite(im):
    # The translucent close glyph changes with the city behind it.
    # Require both labeled buttons and an X at the known position.
    ref=sample("camp_view")
    if ref is not None and im.shape==ref.shape and all(
        cv2.matchTemplate(im[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED)[0,0]>=score
        for x,y,r,b,score in ((507,238,618,271,.95),(660,237,774,270,.95),(858,116,891,149,.78))):
        return "dismiss_invitation",875,133
    if all(same(im,"invite_day",box) for box in ((865,122,884,141),(507,238,618,271),(660,237,774,270))):
        return "dismiss_invitation",875,133
    if all(same(im,"camp_view",box) for box in ((858,116,891,149),(507,238,618,271),(660,237,774,270))):
        return "dismiss_invitation",875,133
    if all(same(im,"invite6",box) for box in ((858,116,891,149),(507,238,618,271),(660,237,774,270))):
        return "dismiss_invitation",875,133

def formation_exit(im):
    from .campaign import quick_deploy
    if same(im,"advisor_map",(33,628,89,675)) and same(im,"city6",(1215,655,1245,683)):
        return "return_from_map",60,652
    if quick_deploy(im) and same(im,"deploy19",(16,14,64,64)):
        return "leave_formation",42,40
    if all(same(im,"leave_formation23",box) for box in (
            (533,114,747,159),(438,307,842,358),(362,486,590,538),
            (706,486,920,538),(430,614,609,664),(669,614,838,663))):
        return "confirm_leave_formation",478,510

def launcher(focus):
    return re.search(r"(?:^|\s)(?:app\.lawnchair|com\.android\.launcher3|com\.netease\.mumu\.launcher)/",focus) is not None

def start_screen(im):
    ref=sample("home_start1")
    # The character and translucent prompt bar are animated independently.
    # Keep the static game-logo guard strict, but allow normal animation to
    # lower the prompt correlation (observed at 0.758 on a real start frame).
    if same(im,"home_start1",(70,32,221,110)) and cv2.matchTemplate(im[578:629,530:750],ref[594:614,552:729],cv2.TM_CCOEFF_NORMED).max()>.70:
        return "start_game",640,602
    # The Vietnamese client animates both the character and the logo, so a
    # static template can miss an otherwise stable start prompt.  Require the
    # exact prompt in its fixed bar plus the version label in the top-right;
    # recover() still requires two consecutive positive frames before tapping.
    labels=read_text(im)
    prompt=any(i.score>.75 and i.norm=="NHAN DE BAT DAU" and
               540<i.cx<740 and 575<i.cy<625 for i in labels)
    version=any(i.score>.75 and i.norm.startswith("PHIEN BAN") and
                i.cx>1000 and i.cy<75 for i in labels)
    if prompt and version:
        return "start_game",640,602

def portrait_offer(i):
    import cv2
    ref=sample("elite_offer")
    if ref is not None and i.shape==ref.shape and all(
            cv2.matchTemplate(i[y:b,x:r],ref[y:b,x:r],cv2.TM_CCOEFF_NORMED).item()>.90
            for x,y,r,b in ((264,266,1006,353),(260,474,1011,549))):
        _,peak,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(i[49:122,1062:1151],ref[63:101,1096:1134],cv2.TM_CCOEFF_NORMED))
        if peak>.93:
            return "close_elite_offer",1081+x,68+y
    if all(same(i,"offer_portraits",box) for box in (
            (1099,65,1128,94),(371,411,913,455),(351,269,921,352),(547,569,723,618))):
        return "close_portrait_offer",1114,81

def vip_close(i):
    from .campaign import advisor_story
    if (same(i,"advisor_vip",(604,65,682,101)) and same(i,"advisor_vip",(1074,65,1108,100))
            and not advisor_story(i)):
        return "close_vip",1091,82

def hidden_map_action(i):
    from .work import city_visible
    if city_visible(i) or i.shape[:2]!=(720,1280):
        return
    def matches(ref,regions,dx,dy):
        return ref is not None and all(cv2.absdiff(i[y:b,x:r],ref[y-dy:b-dy,x-dx:r-dx]).mean()<10 for x,y,r,b in regions)
    if matches(sample("own_enter"),[(862,439,1041,496),(744,246,874,363),(882,233,1016,262)],715,173):
        return "enter_own_city",954,470
    if matches(sample("return_map_nohud"),[(505,390,777,420),(536,202,745,380)],493,192):
        return "find_own_city",640,310
    if all(same(i,"m2_no_hud_city",box) for box in (
            (393,116,497,258),(8,8,108,88),(11,615,98,709),(1148,619,1270,710))):
        return "missing_hud",0,0

def missing_hud_exit(im):
    if all(same(im,"m2_no_hud_exit",b) for b in (
            (547,308,735,356),(422,450,605,496),(686,449,859,501))):
        return "restart_missing_hud",512,475

def restore_hud(bot,p):
    if p!="com.rok.gp.vn" or bot.dry_run or time.monotonic()<getattr(bot,"hud_retry",0):
        return False
    for _ in range(3):
        i=frame(bot,p)
        target=hidden_map_action(i)
        if not target:
            return False
        if target[0]!="missing_hud":
            if not checked_tap(bot,p,lambda j:target if hidden_map_action(j)==target else None):
                return False
            bot.sleep(2)
            continue
        bot.sleep(3)
        if hidden_map_action(frame(bot,p))!=target or bot.stop_requested() or p+"/" not in bot.device.foreground():
            return False
        bot.hud_retry=time.monotonic()+900
        review_error(bot,"city controls missing",i)
        bot.device.shell("input","keyevent","4")
        bot.sleep(1.5)
        if not checked_tap(bot,p,missing_hud_exit):
            return False
        bot.log("Đã thoát game vì mất thanh điều khiển · chờ mở lại.")
        bot.sleep(4)
        return True
    return False

def recover(bot,p,*,resume=False):
    im=frame(bot,p)
    from .notices import calendar_exit,calendar_closed
    if calendar_exit(im):
        ok=checked_tap(bot,p,calendar_exit,ready=calendar_closed)
        if ok:
            bot.log("Đã đóng lịch sự kiện và xác nhận về thành.")
        return ok
    def mail_close(i):
        if all(same(i,"mail_alliance_rank",b) for b in ((1207,13,1254,66),(342,12,461,57),(250,635,445,681))):
            return "leave_alliance_mail",1233,43
    if mail_close(im):
        return checked_tap(bot,p,mail_close,ready=lambda i:not mail_close(i))
    from .academy import _saw,resume_saw
    if _saw(im):
        return resume_saw(bot,p,im)
    from . import feather
    if feather.active(im):
        return feather.finish(bot,p)
    if getattr(getattr(bot,"device",None),"serial",None)=="emulator-5554":
        from . import swordsman
        if swordsman.panel(im):
            return swordsman.leave(bot,p)
    from .iron import next_panel,exit_next
    if next_panel(im):
        return exit_next(bot,p)
    # An interrupted talent flow is left safely instead of being re-applied:
    # cancel the free-plan confirmation/preview, then close the talent page.
    # This never confirms a plan and never stops AUTO for manual checking.
    from .roster import talent_recovery
    if talent_recovery(im):
        return checked_tap(bot,p,talent_recovery)
    # The free-offer badge can open a full-screen first-purchase shop.  Its
    # verified back control already exists in notices; make it available to
    # the generic recovery loop instead of waiting for a later notice pass.
    from .notices import shop_exit
    if shop_exit(im):
        return checked_tap(bot,p,shop_exit)
    from . import guild
    if guild.target(im):
        return guild.resume(bot,p)
    from .campaign import advisor_story
    if advisor_story(im):
        for _ in range(12):
            if not checked_tap(bot,p,advisor_story):
                break
        im=frame(bot,p)
    if portrait_offer(im):
        return checked_tap(bot,p,portrait_offer,ready=lambda i:not portrait_offer(i))
    if vip_close(im):
        return checked_tap(bot,p,vip_close)
    if resume:
        from .campaign import quick_deploy
        if quick_deploy(im):
            return False
    if p in ("com.lilithgame.roc.gp","com.rok.gp.vn") and start_screen(im):
        # MuMu may switch from its SDK reader to ADB immediately after this
        # first positive frame.  That transition can yield one mismatched
        # frame, causing checked_tap's two-frame safety check to reject the
        # prompt.  Retry the *verified* check briefly; checked_tap still
        # requires two consecutive start-screen frames before any tap.
        for _ in range(3):
            if checked_tap(bot,p,start_screen):
                bot.sleep(8)
                return True
            if bot.stop_requested():
                return False
            bot.sleep(.5)
        return False
    from .inventory import close_bag
    if close_bag(im):
        return checked_tap(bot,p,close_bag,ready=lambda i:not close_bag(i))
    from .academy import _research_tree
    if _research_tree(im):
        return checked_tap(bot,p,lambda i:("recover_academy",1116,70) if _research_tree(i) else None)
    from .support_auto import _leave
    from .notices import shop_exit,reward_overlay,exit_event
    if reward_overlay(im):
        if not checked_tap(bot,p,reward_overlay):
            return False
        if exit_event(frame(bot,p)):
            checked_tap(bot,p,exit_event)
        return True
    if exit_event(im):
        return checked_tap(bot,p,exit_event)
    if shop_exit(im):
        bot.next_offer_check=time.monotonic()+3600
        return checked_tap(bot,p,shop_exit)
    if _leave(im)==("close_mail",1232,44):
        return checked_tap(bot,p,lambda i:_leave(i) if _leave(i)==("close_mail",1232,44) else None)
    from .roster import skill_exit,finish_skills,close_book
    if close_book(im):
        return checked_tap(bot,p,close_book)
    if skill_exit(im):
        return finish_skills(bot,p)
    if invite(im):
        return checked_tap(bot,p,invite)
    from .military_auto import _home
    from .work import city_visible
    if _home(im) or formation_exit(im):
        bot.log("Đang thoát kết quả chiến dịch để về thành.")
        visited=set()
        for _ in range(10):
            target=formation_exit(im) or _home(im)
            if target and target not in visited:
                if checked_tap(bot,p,lambda i: target if (formation_exit(i) or _home(i))==target else None):
                    visited.add(target)
            elif city_visible(im):
                return bool(visited)
            else:
                bot.sleep(1)
            im=frame(bot,p)
        return bool(visited) and city_visible(im)
    return False

def review_error(bot,reason,image):
    """Save exact evidence to the assistant inbox even when AUTO continues."""
    bot.log("Cần kiểm tra · %s",reason)
    if getattr(bot,"repair_enabled",False) is True and not bot.dry_run:
        try:
            from .repair_event import submit
            submit(bot,reason,image=image)
        except Exception as exc:
            bot.log("Hộp thư lỗi · không ghi được lỗi: %s",exc)
            report_error(bot,reason)

def report_error(bot,result):
    try:
        from .repair_event import submit
        if getattr(bot,"repair_enabled",False) is True and isinstance(bot.device.serial,str):
            submit(bot,result)
    except Exception as exc:
        bot.log("Hộp thư lỗi · không ghi được: %s",exc)

def screen_signature(im):
    # Ignore clocks, chat and notification badges along the edges.
    return cv2.resize(cv2.cvtColor(im[85:624,160:1120],cv2.COLOR_BGR2GRAY),
                      (32,18),interpolation=cv2.INTER_AREA)

def repeat_count(bot,reason,im):
    current=screen_signature(im)
    previous=vars(bot).get("_last_stall")
    count=1
    if previous and previous[0]==reason and cv2.absdiff(previous[1],current).mean()<6:
        count=previous[2]+1
    bot._last_stall=(reason,current,count)
    if getattr(getattr(bot,"device",None),"serial",None)=="emulator-5554":
        now=time.monotonic()
        recent=[(t,s) for t,s in vars(bot).get("_recent_stalls",[]) if now-t<300][-5:]
        bot._recent_stalls=recent+[(now,current)]
        count=max(count,1+sum(int(cv2.absdiff(s,current).mean()<6) for _,s in recent))
    return count

def change_strategy(bot,p,result):
    """Only back out of known navigation panels. Never repeat a purchase or placement."""
    from .construction import cancel_target
    from .hammer import close_quests,tab
    from .hall_goal import close_upgrade
    from .queues import panel_close
    from .speedups import close as close_boost
    from .revision import ready
    img=frame(bot,p)
    n=repeat_count(bot,result,img)
    if result in ("check card","check placement","check menu"):
        bot.hammer_after=time.monotonic()+300
    elif n<2:
        return
    def leave(i):
        if tab(i,"military6") or tab(i,"economy6"):
            return "close_menu",640,170
        return close_quests(i) or panel_close(i) or close_boost(i) or close_upgrade(i)
    target=cancel_target(img) or leave(img)
    if target and (n<3 or getattr(bot.device,"serial",None)!="emulator-5554"):
        def identify(i):
            if (cancel_target(i) or leave(i))==target:
                return target
        if checked_tap(bot,p,identify,ready=lambda i:not identify(i)):
            bot.log("Đã thoát màn kẹt %s · chuyển việc khác.",target[0])
            bot._last_stall=None
            return "recovered"
    if n<3:
        return
    if n==3:
        review_error(bot,"repeated screen "+result,img)
    bot.log("Cùng màn hình %d lượt · tạm ngưng bấm, chờ thay đổi hoặc bản sửa.",n)
    sig=screen_signature(img)
    for _ in range(20):
        if bot.stop_requested():
            return "stopped"
        bot.sleep(3)
        if ready(getattr(bot,"loaded_revision",None)):
            return "reload_verified"
        if cv2.absdiff(sig,screen_signature(frame(bot,p))).mean()>=6:
            bot._last_stall=None
            return "changed"
    return "unchanged"

def supervise(bot,p,execute):
    if not execute:
        return _session(bot,p,execute)
    import time
    delay=15
    while not bot.stop_requested():
        started=time.monotonic()
        try:
            result=_session(bot,p,True)
        except LostFocus:
            if bot.stop_requested():
                return "stopped"
            bot.log("Game lost focus, waiting for game or MuMu launcher.")
            result="check device"
        except ADBError:
            result="check device"
        except Exception as exc:
            if not bot.stop_requested():
                report_error(bot,"exception "+type(exc).__name__)
            raise
        if bot.stop_requested():
            return "stopped"
        if type(result) is str and result not in ("completed","stopped","done","goal","preview"):
            report_error(bot,result)
        # Only retry states that can be re-read. Never replay an unverified upgrade.
        if result not in ("check screen","screen changed","check city","check device",
                          "check quests","dependency loop","check skills","check roster",
                          "check research","check prerequisite","check quest prerequisite",
                          "check builder","check decorations","check quest level","wrong building","check book","check summon","check stars","check training","check card","check placement","check menu"):
            return result
        if result in ("check screen","screen changed","check city","check card","check placement","check menu","check quests") and getattr(bot,"fast_ui",False) is True:
            try:
                status=change_strategy(bot,p,result)
                if status in ("reload_verified","stopped"):
                    return status
                # change_strategy already waited a full minute after repeated misses.
                if (status=="unchanged" and result=="check screen"
                        and getattr(bot.device,"serial",None)=="emulator-5554"):
                    bot.log("Máy 1 · Theo dõi thêm tối đa 60 giây trước khi đọc lại nhiệm vụ.")
                    from .revision import ready
                    sig=screen_signature(frame(bot,p))
                    for _ in range(20):
                        if bot.stop_requested():
                            return "stopped"
                        bot.sleep(3)
                        if ready(getattr(bot,"loaded_revision",None)):
                            return "reload_verified"
                        if cv2.absdiff(sig,screen_signature(frame(bot,p))).mean()>=6:
                            break
                if status in ("changed","recovered","unchanged"):
                    delay=15
                    continue
            except (ADBError,LostFocus):
                pass
        reader=getattr(bot.device,"sdk_reader",None)
        if result in ("check skills","check roster","check screen","check city","check quests") and getattr(reader,"proc",None) is not None and type(reader).__name__=="Reader":
            reader.close()
            reader.retry=time.monotonic()+90
            bot.log("MuMu SDK → ADB · thử lại màn hình %s",result)
        if time.monotonic()-started>300:
            delay=15
        bot.log("AUTO retry %s in %ds",result,delay)
        bot.sleep(delay)
        from .revision import ready
        if ready(getattr(bot,"loaded_revision",None)):
            bot.log("Nạp lại mã đã kiểm thử trước khi thử lại.")
            return "reload_verified"
        delay=min(delay*2,45)
    return "stopped"

def _session(bot,p,execute):
    from .hall_goal import run_goal
    for attempt in range(4):
        if bot.stop_requested():
            return "stopped"
        try:
            if execute:
                focus=bot.device.foreground()
                if launcher(focus) and p in ("com.lilithgame.roc.gp","com.rok.gp.vn"):
                    if bot.stop_requested() or not launcher(bot.device.foreground()):
                        return "check device"
                    bot.log("Đang mở lại game trên MuMu.")
                    bot.device.shell("monkey","-p",p,"-c","android.intent.category.LAUNCHER","1")
                    for _ in range(18):
                        bot.sleep(2)
                        if p+"/" in bot.device.foreground():
                            break
                recover(bot,p,resume=True)
            result=run_goal(bot,p,execute)
            if result not in ("check screen","screen changed","check city") or not execute:
                return result
            if result=="check screen" and restore_hud(bot,p):
                return "check device"
            if not recover(bot,p):
                diagnostic(bot,p)
                return result
        except ADBError:
            if not execute or attempt==3:
                raise
            report_error(bot,"ADB disconnected")
            bot.log("ADB mất kết nối, thử lại sau %d giây.",10*(attempt+1))
            bot.sleep(10*(attempt+1))
            if bot.stop_requested():
                return "stopped"
            try:
                addr=bot.device.serial
                bot.device.ensure_connected(addr if re.fullmatch(r"127\.0\.0\.1:\d+",addr) else None)
            except ADBError:
                continue
    return "check device"
