"""Conservative China Lv1-2 production grouping for MuMu machine 2."""
import cv2
import numpy as np
from .auto import sample
from .hammer import hammer
from .layout_tools import SERIAL

POINTS = dict(hall=(453,212), farm=(519,411), quarry=(419,482),
              mill=(277,541), store=(640,314), tavern=(659,465))


def locate(im):
    if im.shape != (720,1280,3) or not hammer(im):
        return {}
    out={}
    for name,(x,y) in POINTS.items():
        tpl=sample("pilot_groups")[y-29:y+27,x-46:x+46]
        scores=cv2.matchTemplate(im,tpl,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(a,b)=cv2.minMaxLoc(scores)
        if peak<.82:
            continue
        scores[max(0,b-32):b+33,max(0,a-50):a+51]=0
        if scores.max()<.78:
            out[name]=(a+46,b+29)
    return out


def clear(im,x,y):
    # Require a clean grass diamond with a margin around the footprint.
    if not 226<x<1070 or not 174<y<553:
        return False
    area=im[y-64:y+80,x-103:x+103]
    mask=np.zeros(area.shape[:2],np.uint8)
    cv2.fillConvexPoly(mask,np.array([(0,72),(103,0),(205,72),(103,143)]),255)
    grass=cv2.inRange(cv2.cvtColor(area,cv2.COLOR_BGR2HSV),(28,55,80),(53,245,255))
    return cv2.countNonZero(cv2.bitwise_and(mask,grass))>.97*cv2.countNonZero(mask)


def plan(im):
    found=locate(im)
    if not {"farm","quarry","mill"}<=found.keys():
        return []
    # Preserve the farm/quarry anchor; extend the diagonal towards the mill.
    x,y=found["quarry"]
    a,b=found["farm"]
    if not (75<a-x<155 and 38<y-b<105):
        return []
    u,v=found["mill"]
    if 80<x-u<175 and 32<v-y<113:
        return []
    if 225<u<1060 and 138<v<548:
        # Try observed grid spacing too when the default footprint is blocked.
        for dest in ((x-142,y+59),(2*x-a,2*y-b)):
            if 80<x-dest[0]<175 and 32<dest[1]-y<113 and clear(im,*dest):
                return [("mill",(u,v),dest)]
    return []


def preview_green(im,x,y):
    # Two lower edges of a green placement diamond, no red footprint.
    roi=im[y+12:y+100,x-104:x+104]
    green=cv2.inRange(roi,(0,165,0),(99,255,90))
    red=cv2.inRange(roi,(0,0,165),(85,85,255))
    return (cv2.countNonZero(red)<32 and cv2.countNonZero(green[:,:104])>95
            and cv2.countNonZero(green[:,104:])>95)


def run(bot,p,execute=False):
    d=bot.device
    def safe():
        return (d.serial==SERIAL and p=="com.rok.gp.vn" and
                not bot.stop_requested() and p+"/" in d.foreground())
    if not safe():
        return "skip"
    im=d.screenshot()
    moves=plan(im)
    if not moves:
        f=locate(im)
        if {"farm","quarry","mill"}<=f.keys():
            x,y=f["quarry"]
            u,v=f["mill"]
            a,b=f["farm"]
            if 80<x-u<175 and 32<v-y<113 and 75<a-x<155 and 38<y-b<105:
                return "aligned"
        return "skip"
    if not execute or bot.dry_run:
        return "preview"
    name,(x,y),(u,v)=moves[0]
    if not safe() or plan(d.screenshot())!=moves:
        return "skip"
    # Never use swipe for a relocation: it would release before verification.
    def motion(action,a,b):
        d.shell("input","motionevent",action,str(a),str(b))
    released=False
    try:
        motion("DOWN",x,y)
        bot.sleep(1.6)
        if not safe():
            return "check layout"
        for i in range(1,9):
            motion("MOVE",x+(u-x)*i//8,y+(v-y)*i//8)
        bot.sleep(.45)
        for _ in range(2):
            if not safe():
                return "check layout"
            shot=d.screenshot()
            if not preview_green(shot,u,v):
                return "check layout"
            tile=sample("pilot_groups")[512:568,231:323]
            patch=shot[v-55:v+54,u-80:u+80]
            if cv2.matchTemplate(patch,tile,cv2.TM_CCOEFF_NORMED).max()<.8:
                return "check layout"
        motion("UP",u,v)
        released=True
    finally:
        if not released:
            motion("CANCEL",x,y)
    bot.sleep(1)
    pos=locate(d.screenshot()).get(name)
    if pos and abs(pos[0]-u)<38 and abs(pos[1]-v)<30:
        return "moved"
    return "check layout"
