"""One pass through the supported city actions, then campaign."""
from functools import lru_cache
import cv2
from .city import ROOT, navigate, run_city
from .work import act, capture, city_visible, scan
from .campaign import campaign
from .bot import BotStopped
from .construction import cancel_target

# Match both the panel chrome and its close control. Never send blind BACK.
PANELS = {
    "hero_exp": ((520,60,760,100), (1080,60,1120,100)),
    "hero_panel": ((862,106,990,140), (22,18,60,60)),
    "build_menu": ((22,368,94,454), None),
    "s11_mail": ((502,6,640,70), (1214,20,1250,60)),
    "infantry_panel": ((500,65,765,105), (1076,63,1118,102)),
    **{key: ((510,68,730,100),(1074,62,1109,101)) for key in
       ("hall_requirements","wall_panel","mill_panel","barracks_panel","social_panel")},
}


@lru_cache(None)
def sample(key):
    return cv2.imread(str(ROOT/"shots"/(key+".png")))


def same(img,key,box):
    ref = sample(key)
    if ref is None or img.shape!=ref.shape:
        return False
    x,y,r,b=box
    return cv2.absdiff(img[y:b,x:r],ref[y:b,x:r]).mean()<9


def close_target(img):
    for name,(title,button) in PANELS.items():
        if button and same(img,name,title) and same(img,name,button):
            x,y,r,b=button
            return name,(x+r)//2,(y+b)//2
    return None


class LostFocus(BotStopped):
    pass

def frame(bot,package):
    data=capture(bot,package)
    if not data:
        if bot.stop_requested():
            raise BotStopped("STOP")
        if package+"/" not in bot.device.foreground():
            raise LostFocus("Game is not in foreground")
    if not data or data[1:]!=(1280,720):
        raise BotStopped("Mở game ở độ phân giải 1280×720 và kiểm tra file STOP.")
    return data[0]


def checked_tap(bot,package,identify,*,ready=None,initial=None):
    target=identify(frame(bot,package) if initial is None else initial)
    if not target:
        return False
    before=frame(bot,package)
    if identify(before)!=target or bot.stop_requested():
        return False
    if package+"/" not in bot.device.foreground():
        return False
    pilot=getattr(bot.device,"serial",None)=="emulator-5554" and getattr(bot,"dry_run",False) is False
    if pilot:
        from .tap_verify import blocked, transition, failed
        if blocked(bot,target,before):
            return False
    fast=getattr(bot,"fast_ui",False) is True
    delay=1.6 if ready is None else .22
    if fast and (ready is not None or target[0].startswith(("scope_","quest","claim","help_all","main_tab","close_quests","open_upgrade","select_hall","deselect","leave_shop","close_mail","collect_","speedup_x","building_","universal_","select_construction","close_speedups"))):
        delay=.08 if ready is not None else .38
    bot.tap(*target[1:],delay,target[0])
    if pilot and ready is None:
        # Two observations protect against transient highlights and fades.
        streak=0
        for delay in (0,.12,.22,.35,.55,.65):
            if delay:
                bot.sleep(delay)
            after=frame(bot,package)
            if transition(before,after,target,identify):
                streak+=1
                if streak==2:
                    return True
            else:
                streak=0
        failed(bot,target,before,after)
        return False
    if ready is not None:
        # MuMu can keep returning the verified pre-tap SDK frame while it
        # switches to ADB.  Poll long enough to cover that handoff, but never
        # relax the caller's postcondition or repeat the tap.
        for _ in range(12):
            after=frame(bot,package)
            if ready(after):
                return True
            bot.sleep(.06 if fast else .22)
        # ADB and SDK may briefly show the previous frame during transitions.
        bot.sleep(.5)
        after=frame(bot,package)
        if not ready(after):
            if pilot:
                failed(bot,target,before,after)
            else:
                from .recovery import review_error
                review_error(bot,"click unverified "+target[0],after)
            return False
    return True


def deselect_target(img):
    # Only dismiss a recognized radial building menu on unobstructed grass.
    for task in ("barracks","mill","hall","wall","social"):
        move=navigate(img,task)
        if move and move[0]=="open_upgrade":
            break
    else:
        return None
    # City lighting and the selected-building shade can push otherwise safe
    # grass outside the narrow daytime range used by older captures.  Prefer
    # stable, known city points and exclude the radial controls around the
    # selected building before falling back to the largest grass clearing.
    grass=cv2.inRange(cv2.cvtColor(img,cv2.COLOR_BGR2HSV),(28,75,45),(55,220,225))
    grass[:170]=0
    grass[595:]=0
    grass[:,:220]=0
    grass[:,1070:]=0
    distance=cv2.distanceTransform(grass,cv2.DIST_L2,5)
    move=navigate(img,task)
    if move:
        _,cx,cy=move
        distance[max(0,cy-135):cy+135,max(0,cx-260):cx+260]=0
    for x,y in ((832,560),(368,548),(928,480),(336,224),(864,256)):
        if distance[y,x]>24:
            return ("deselect_"+task,x,y)
    _,radius,_,point=cv2.minMaxLoc(distance)
    if radius>30:
        return ("deselect_"+task,*(round(v/16)*16 for v in point))


def return_city(bot,package):
    dismissed=False
    for _ in range(4):
        img=frame(bot,package)
        if cancel_target(img):
            if dismissed or not checked_tap(bot,package,cancel_target):
                return False
            dismissed=True
            continue
        if city_visible(img):
            return True
        if not dismissed and not close_target(img) and deselect_target(img):
            if not checked_tap(bot,package,deselect_target):
                return False
            dismissed=True
            continue
        if same(img,"build_menu",PANELS["build_menu"][0]) and same(img,"build_menu",(20,482,95,552)):
            again=frame(bot,package)
            if not (same(again,"build_menu",PANELS["build_menu"][0]) and
                    same(again,"build_menu",(20,482,95,552))) or bot.stop_requested():
                return False
            bot.back(1.5)
            continue
        if not close_target(img) or not checked_tap(bot,package,close_target):
            return False
    return city_visible(frame(bot,package))


def mail(bot,package):
    def button(name):
        def identify(img):
            m=bot.matcher.find(img,name,.91)
            if m:
                return name,m.x,m.y
        return identify
    if not checked_tap(bot,package,button("menu_thu")):
        return "skip"
    def claim(img):
        if close_target(img) and close_target(img)[0]=="s11_mail":
            return button("state_mail")(img)
    if not checked_tap(bot,package,claim):
        return "skip"
    def reward(img):
        if same(img,"s12_mail_after_claim",(553,121,737,157)):
            return button("btn_xacnhan")(img)
    checked_tap(bot,package,reward)
    return "mail checked"


def run_auto(bot,package,execute=False):
    img=frame(bot,package)
    if cancel_target(img) or (not city_visible(img) and deselect_target(img)):
        bot.log("Đang chọn công trình. Auto sẽ bỏ chọn trước khi chạy.")
        if not execute:
            return "preview"
        if not return_city(bot,package):
            return "check screen"
        img=frame(bot,package)
    if not city_visible(img):
        bot.log("Hãy về thành phố và mở menu có nút Báo Thù.")
        return "open city"
    bot.log("Auto · %d điểm thu hoạch · %s",len(scan(img)[0]),
            "Thư → Tôn Tử → Bộ binh → Nâng nhà → Xây nhà → Báo Thù")
    if not execute:
        for task in ("hall","mill","barracks","infantry"):
            bot.log("%s · %s",task,"đã thấy" if navigate(img,task) else "chưa thấy")
        return "preview"

    upgraded=False
    for task,label in (("harvest","Thu hoạch"),("mail","Nhận thư"),("hero","Tôn Tử"),
                       ("infantry","Luyện bộ binh"),("grow","Nâng nhà theo điều kiện"),
                       ("mill","Nâng nhà máy gỗ"),("barracks","Nâng doanh trại"),
                       ("build-mill","Xây nhà máy gỗ")):
        img=frame(bot,package)
        if not city_visible(img):
            return "check screen"
        if upgraded and task in ("mill","barracks"):
            continue
        bot.log("Auto · %s",label)
        if task=="mail":
            result=mail(bot,package)
        elif task in ("harvest","hero","build-mill"):
            result=act(bot,task,package,"execute")
        else:
            if not navigate(img,"hall" if task=="grow" else task):
                bot.log("Bỏ qua %s vì không thấy công trình sẵn sàng.",label)
                continue
            result=run_city(bot,task,package,"execute")
            if task!="infantry" and result in ("tap unverified","upgrade observed"):
                upgraded=True
        bot.log("%s · %s",label,result)
        if task=="build-mill" and result=="screen changed" and cancel_target(frame(bot,package)):
            bot.log("Bỏ qua vị trí đặt nhà chưa xác minh.")
            result="skip"
        if result in ("stopped","screen changed","confirmation pending","repeated screen"):
            return result
        if not return_city(bot,package):
            bot.log("Cần kiểm tra màn hình sau bước %s. Không bấm tiếp.",label)
            return "check screen"
    bot.log("Auto · Chiến dịch tối đa 3 trận")
    return campaign(bot,package,3,True)
