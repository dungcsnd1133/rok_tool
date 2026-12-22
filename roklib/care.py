import cv2
from .auto import checked_tap, frame, sample, same
from .work import act, city_visible

def hospital(im):
    if not city_visible(im):
        return
    for name,key in (("collect_healed","healed24"),("hospital","care6")):
        ref=sample(key)
        if ref is None or ref.shape!=im.shape:
            continue
        tpl=ref[364:399,755:789]
        scores=cv2.matchTemplate(im[130:595,192:1180],tpl,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(x,y)=cv2.minMaxLoc(scores)
        if peak>.976:
            return name,x+209,y+147

def panel(im):
    return same(im,"heal24",(500,65,784,102)) and same(im,"heal24",(1074,62,1109,101))

def heal(im):
    if not panel(im) or not same(im,"heal24",(853,553,1050,585)):
        return
    import re
    from .ocr import read_text
    prices=im[480:533,550:1070].copy()
    prices[:,100:130]=0
    prices[:,355:390]=0
    if cv2.countNonZero(cv2.inRange(prices,(0,0,175),(120,120,255)))>12:
        return
    items=read_text(im)
    amounts=[i for i in items if 550<i.cx<1070 and 480<i.cy<532]
    if len(amounts)!=2 or not all(i.score>.60 and re.fullmatch(r"[1-9]\d{0,2}",i.norm) for i in amounts):
        return
    if any(i.norm in ("MUA","XAC NHAN","KHONG DU","DA QUY","CANH BAO") for i in items):
        return
    if any(918<i.cx<1020 and 585<i.cy<610 and re.fullmatch(r"00 [0-5]\d [0-5]\d",i.norm) and i.score>.6 for i in items):
        return "heal",954,569

def maintain(bot,p):
    if bot.dry_run or bot.stop_requested():
        return
    if not panel(frame(bot,p)):
        act(bot,"harvest",p,"execute")
        if not checked_tap(bot,p,hospital,ready=panel):
            return
    if checked_tap(bot,p,heal):
        bot.log("Đã chọn chữa lành theo thời gian.")
        bot.sleep(3)
        checked_tap(bot,p,lambda i: t if (t:=hospital(i)) and t[0]=="collect_healed" else None)
    if panel(frame(bot,p)):
        checked_tap(bot,p,lambda i:("close_hospital",1091,82) if panel(i) else None)
