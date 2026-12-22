"""Single military pass: one timed batch, one common XP use, one PvE battle."""
from .auto import checked_tap, frame, return_city, same
from .campaign import campaign
from .city import navigate, panel
from .work import act, city_visible


def _training(img):
    import cv2
    from .auto import sample
    ref=sample("infantry_panel")
    for x,y,r,b in ((1010,409,1041,434),(749,472,799,496),(921,472,976,496),(962,592,1038,617)):
        if cv2.absdiff(img[y:b,x:r],ref[y:b,x:r]).mean()>2:
            return None
    # Verify the ordinary timed button, unit and price again after OCR.
    if all(same(img, "infantry_panel", box) for box in (
        (475, 65, 800, 104), (585, 133, 675, 226), (1001, 399, 1053, 443),
        (700, 461, 976, 507), (890, 560, 1079, 622),
    )):
        return "train_20_infantry", 984, 577


def _train(bot, p):
    def ready(im):
        if city_visible(im) and same(im,"troops6",(980,194,1016,223)) and same(im,"troops6",(930,264,1073,316)):
            return "collect_infantry",999,210
    if ready(frame(bot,p)):
        checked_tap(bot,p,ready)
    for expected in ("select_infantry", "open_training"):
        def target(img):
            move = navigate(img, "infantry")
            if expected=="select_infantry" and city_visible(img) and same(img,"idle_barracks6",(941,224,1081,315)) and same(img,"idle_barracks6",(977,189,1020,216)):
                return expected,998,267
            if move and move[0] == expected:
                return move
            if expected=="select_infantry" and city_visible(img) and all(
                    same(img,"science6",box) for box in ((939,99,995,139),(1015,146,1185,211),(940,158,989,218))):
                return expected,1097,174
        if not checked_tap(bot, p, target):
            return "skip"
    img = frame(bot, p)
    if not _training(img) or panel(img, "infantry")[0] != "ready":
        return "skip"
    return "training requested" if checked_tap(bot, p, _training) else "screen changed"


def _home(img):
    # The stage 22 tutorial locks both result buttons until the checkbox is tapped.
    if same(img,"now",(201,23,652,128)) and all(same(img,"m2_stage22_guide",box) for box in (
            (350,140,530,164),(253,661,646,697),(221,584,404,635))):
        import cv2
        from .auto import sample
        ref=sample("m2_stage22_guide")
        arrow=ref[652:696,66:121]
        if (cv2.matchTemplate(img[638:713,:177],arrow,cv2.TM_CCOEFF_NORMED).max()>.89
                and cv2.countNonZero(cv2.inRange(img[649:700,190:248],(0,160,0),(130,255,150)))<15):
            return "stage22_auto_guide",222,676

    if all(same(img,"retry7",box) for box in ((470,33,802,107),(425,609,599,661),(688,614,843,661))):
        return "defeat_home",513,637
    if all(same(img,"victory_vn1",box) for box in (
            (402,32,876,97),(427,584,602,632),(420,244,860,265))):
        return "victory_home",514,609
    for key, box, button in (
        ("s28_after_bot_run1", (201, 23, 652, 128), (216, 606, 407, 666)),
        ("now", (201, 23, 652, 128), (218, 578, 407, 639)),
        ("s07_after_afk_claim", (440, 17, 840, 63), (19, 18, 73, 72)),
    ):
        if same(img, key, box) and same(img, key, button):
            x, y, r, b = button
            return key, (x+r)//2, (y+b)//2


def run(bot, p, *, train=True):
    """Run from a visible city with its command menu open. No world-map actions."""
    if bot.stop_requested() or p + "/" not in bot.device.foreground():
        return "stopped"
    if not city_visible(frame(bot, p)):
        return "open city"
    if bot.dry_run:
        return "preview"
    if train:
        result = _train(bot,p)
        bot.log("Bộ binh · %s",result)
        if result in ("screen changed","stopped","repeated screen"):
            return result
    if not return_city(bot,p):
        return "check screen"
    result = campaign(bot, p, 1, True, timeout=180)
    if result in ("completed", "defeat limit"):
        from .recovery import recover
        if not city_visible(frame(bot,p)) and not recover(bot,p):
            return "check screen"
    return result
