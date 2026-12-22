"""Recognize timed Cưa tay offers and recover interrupted research."""
import cv2
from .auto import checked_tap, frame, sample, same
from .work import city_visible


def _city(im):
    return city_visible(im) and not same(im, "alliance_center6", (848, 323, 1090, 362))


def _bubble(im):
    """Follow one unobscured blue flask bubble on an idle city."""
    if not _city(im):
        return
    ref = sample("science6")[285:326, 1125:1178]
    scores = cv2.matchTemplate(im, ref, cv2.TM_CCOEFF_NORMED)
    _, peak, _, (x, y) = cv2.minMaxLoc(scores)
    if peak < .955 or x < 206 or x > 1180 or not 138 <= y <= 548:
        return
    scores[y-32:y+33, x-36:x+37] = 0
    if scores.max() > .91 or cv2.absdiff(im[y:y+41, x:x+53], ref).mean() > 12:
        return
    return "research", x+26, y+20


def _tree(im):
    return (same(im, "research6", (485, 54, 795, 93))
            and same(im, "research6", (1098, 53, 1135, 88))
            and same(im, "research6", (35, 151, 105, 212)))


def _research_tree(im):
    """Recognize the shared research-tree chrome, regardless of selected tab."""
    return (same(im, "research6", (1098, 53, 1135, 88))
            and same(im, "research6", (150, 45, 430, 92))
            and same(im, "research6", (150, 105, 430, 145)))


def _economy_tab(im):
    if _research_tree(im) and not _tree(im):
        return "economy_research_tab", 76, 180


def _choose(im):
    if not _tree(im):
        return
    for name, y in (("saw", 469),):
        if (same(im, "research6", (491, y-33, 559, y+33))
                and same(im, "research6", (574, y-18, 661, y+14))
                and same(im, "research6", (619, y+24, 650, y+37))):
            return name, 524, y


def _close_tree(im):
    if _tree(im):
        return "close_research_tree", 1116, 70


def _saw(im):
    return (same(im, "saw6", (576, 68, 707, 102))
            and same(im, "saw6", (1074, 62, 1109, 101))
            and same(im, "saw6", (319, 242, 469, 392)))


def saw_three(i):
    if not _saw(i):
        return
    ref=sample("saw_level3")
    for x,y,r,b in ((647,179,801,213),(375,529,415,555),(690,400,1053,442),(902,503,1060,534),(909,537,940,560)):
        if cv2.absdiff(i[y:b,x:r],ref[y:b,x:r]).mean()>3:
            return
    return "saw_three_timed",982,522

def stock(items):
    import re
    out=[]
    for x in (847,970,1094):
        labels=[t.norm for t in items if abs(t.cx-x)<21 and t.cy<40 and t.score>.65]
        if len(labels)!=1:
            return
        v=labels[0]
        if re.fullmatch(r"\d{2,3} \dK",v):
            out.append(int(v[:-1].replace(" ",""))*100)
        elif re.fullmatch(r"\d{1,3} \d{3}",v):
            out.append(int(v.replace(" ","")))
        else:
            return
    return out

def started(before,after):
    return bool(before and after and all(abs(a-b-cost)<=200 for a,b,cost in zip(before,after,(20000,20000,15000))))

def resume_saw(bot,p,i):
    from .ocr import read_text
    from .recovery import review_error
    if bot.dry_run or not _saw(i):
        return False
    before=stock(read_text(i)) if saw_three(i) else None
    sent=False
    if before and all(v>=cost+54500 for v,cost in zip(before,(20000,20000,15000))):
        def verify(j):
            if cv2.absdiff(i[10:36,805:1132],j[10:36,805:1132]).mean()<2:
                return saw_three(j)
        sent=checked_tap(bot,p,verify,ready=lambda j:_research_tree(j) or _city(j))
    j=frame(bot,p)
    if _saw(j):
        if not checked_tap(bot,p,lambda k:("close_saw",1091,81) if _saw(k) else None,
                           ready=lambda k:_research_tree(k) or _city(k)):
            return False
        j=frame(bot,p)
    if _research_tree(j):
        if not checked_tap(bot,p,lambda k:("leave_academy",1116,70) if _research_tree(k) else None,ready=_city):
            return False
        j=frame(bot,p)
    if sent and _city(j):
        if started(before,stock(read_text(j))):
            bot.log("Cưa tay cấp 3 · đã xác nhận trừ 20.000 lương, 20.000 gỗ, 15.000 đá.")
        else:
            review_error(bot,"saw three cost unverified",j)
    elif not sent:
        bot.log("Cưa tay · bỏ qua khi chưa xác nhận đúng cấp, chi phí hoặc tài nguyên.")
    return _city(j)

def academy(im):
    if not _saw(im):
        return _choose(im) or _economy_tab(im) or _bubble(im)
    ref = sample("saw6")
    for x,y,r,b in ((647,179,801,213), (375,529,415,555),
                    (722,402,753,439), (763,411,809,433),
                    (907,404,941,440), (950,411,996,433),
                    (904,504,1060,535), (910,536,1060,562)):
        if cv2.absdiff(im[y:b,x:r], ref[y:b,x:r]).mean() > 3:
            return
    red = cv2.inRange(im[395:448,642:1068], (0,0,170), (125,125,255))
    expected = cv2.inRange(ref[395:448,642:1068], (0,0,170), (125,125,255))
    if cv2.countNonZero(cv2.subtract(red, expected)) > 10:
        return
    return "research_saw", 982, 522


def run(bot, p):
    seen = set()
    for _ in range(4):
        im = frame(bot, p)
        move = academy(im)
        if bot.dry_run:
            return move or "skip"
        if move is None:
            if saw_three(im):
                return 'city' if resume_saw(bot,p,im) else 'check screen'
            if _saw(im):
                checked_tap(bot,p,lambda i:("close_saw",1091,81) if _saw(i) and not academy(i) else None)
                im=frame(bot,p)
            if _tree(im):
                from .speedups import research as boost_research
                boost_research(bot,p)
                checked_tap(bot, p, _close_tree)
                return "city" if _city(frame(bot, p)) else "check screen"
            return "skip" if _city(im) else "check screen"
        if move[0] in seen or not checked_tap(bot, p, lambda i: move if academy(i) == move else None):
            return "check screen"
        seen.add(move[0])
        if move[0] == "research_saw":
            if _tree(frame(bot, p)):
                from .speedups import research as boost_research
                boost_research(bot,p)
                checked_tap(bot, p, _close_tree)
            return "research tapped" if _city(frame(bot, p)) else "check screen"
    return "check screen"
