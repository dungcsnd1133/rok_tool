"""One bounded city support pass. Do not dismiss unidentified dialogs."""
import cv2

from . import hammer, notices, support
from .auto import checked_tap, frame, same, sample
from .ocr import read_text
from .work import city_visible


def _invite(im):
    if (same(im, "invite6", (862, 117, 885, 145))
            and same(im, "invite6", (504, 235, 611, 270))
            and same(im, "invite6", (663, 237, 762, 271))):
        return "dismiss_invitation", 873, 131


def _city(im):
    return (city_visible(im) and not _invite(im)
            and not same(im, "alliance_center6", (848, 323, 1090, 362)))


def _leave(im):
    from .notices import report_header,shop_exit,reward_overlay
    if reward_overlay(im):
        return reward_overlay(im)
    if shop_exit(im):
        return shop_exit(im)
    if report_header(im):
        return "close_mail",1232,44
    if same(im, "s12_mail_after_claim", (555, 120, 722, 151)) and same(
            im, "s12_mail_after_claim", (541, 504, 729, 551)):
        return "accept_mail_reward", 640, 530
    if same(im, "s11_mail", (1212, 23, 1254, 62)) and (
            same(im, "s11_mail", (510, 15, 620, 64))
            or same(im, "report6", (505, 4, 640, 59))):
        return "close_mail", 1232, 44
    for ref in ("novice6", "explorer6"):
        if same(im, ref, (78, 5, 347, 45)) and same(im, ref, (19, 10, 55, 46)):
            return "leave_event", 37, 29
    return hammer.close_quests(im) or _invite(im)


def _return(bot, p):
    seen = set()
    for _ in range(4):
        im = frame(bot, p)
        if _city(im):
            return True
        target = _leave(im)
        if not target or target in seen:
            return False
        seen.add(target)
        if not checked_tap(bot, p, lambda i: target if _leave(i) == target else None):
            return False
    return bool(_city(frame(bot, p)))


def _help(im):
    if not same(im, "daily6", (1074, 62, 1109, 101)):
        return
    items = read_text(im)
    result = support.decide(items)
    if any(any(flag in i.norm for flag in ("GIA NHAP", "THAM GIA", "ROI LIEN MINH",
                                             "QUYEN GOP", "MOI VAO")) for i in items):
        return
    if not result or result[:2] != ("alliance", "help_all"):
        return
    if not any(i.norm in ("TRO GIUP LIEN MINH", "GIUP DO LIEN MINH")
               and i.score > .9 and 390 < i.cx < 890 and 55 < i.cy < 108 for i in items):
        return
    _, action, x, y = result
    if not (260 < x < 1040 and 500 < y < 645):
        return
    area = im[y-12:y+12, x-46:x+46]
    if cv2.countNonZero(cv2.inRange(area, (175, 105, 0), (255, 255, 125))) > 800:
        return action, x, y

def _close_help(im):
    if same(im, "daily6", (1074, 62, 1109, 101)) and any(
            i.norm in ("TRO GIUP LIEN MINH", "GIUP DO LIEN MINH") and i.score > .9
            and 390 < i.cx < 890 and 55 < i.cy < 108 for i in read_text(im)):
        return "close_help", 1091, 82


def run(bot, p, *, include_quests=True):
    """Return 'city' only on a recognized city after bounded attempts."""
    if bot.dry_run:
        return "preview"
    start = frame(bot, p)
    if not _city(start) and _help(start):
        if not checked_tap(bot, p, _help):
            return "check screen"
        checked_tap(bot, p, _close_help)
    if not _return(bot, p):
        return "check screen"
    if include_quests and hammer.quests(frame(bot, p)):
        hammer.collect_rewards(bot, p)
        if not _return(bot, p):
            return "check screen"
    if notices.notice(frame(bot, p)):
        notices.run(bot, p)
        if not _return(bot, p):
            return "check screen"
    return "city"
