"""Machine 2 layout helpers. No game input unless explicitly armed."""
import cv2
from .auto import sample
from .adb import Device
from .construction import cancel_target
from .hammer import place, hammer

SERIAL = "127.0.0.1:16416"
PACKAGE = "com.rok.gp.vn/"


def trees(im):
    """Visible elm suggestions only. Pan for objects near controls or edges."""
    candidates = []
    for x,y in [(640,351),(327,323),(448,255)]:
        ref = sample("tree_select6")[y-37:y+28,x-38:x+38]
        scores = cv2.matchTemplate(im,ref,cv2.TM_CCOEFF_NORMED)
        peaks = cv2.dilate(scores,cv2.getStructuringElement(0,(65,65)))
        for j,i in zip(*((scores>.72)&(scores==peaks)).nonzero()):
            u,v = int(i)+38,int(j)+37
            if 85<u<1195 and 135<v<560 and (u>205 or 390<v<485):
                candidates.append((float(scores[j,i]),u,v))
    result=[]
    for _,x,y in sorted(candidates,reverse=True):
        if all((a-x)**2+(b-y)**2>55**2 for a,b in result):
            result.append((x,y))
    return result


def store_target(im):
    """Require both Vietnamese elm name and blue box at expected offset."""
    found=[]
    for x,y,w,h in [(604,207,72,28),(693,468,50,46)]:
        ref=sample("elm6")[y:y+h,x:x+w]
        _,peak,_,(u,v)=cv2.minMaxLoc(cv2.matchTemplate(im,ref,cv2.TM_CCOEFF_NORMED))
        if peak<.93:
            return
        found.append((u+w//2,v+h//2))
    (a,b),(x,y)=found
    if abs(x-a-78)<10 and abs(y-b-270)<14 and 65<x<1220 and 285<y<680:
        return x,y


def green_target(im):
    """Existing placement mode only. Require the green diamond under the building."""
    choice=place(im)
    if choice:
        _,x,y=choice
        area=im[y+135:y+305,x-213:x+67]
        if area.size and cv2.countNonZero(cv2.inRange(area,(0,170,0),(100,255,90)))>200:
            return x,y


class Layout:
    def __init__(self, execute=False):
        self.device=Device(SERIAL)
        self.execute=execute

    def read(self):
        if self.device.serial!=SERIAL or PACKAGE not in self.device.foreground():
            raise RuntimeError("Machine 2 game not in foreground")
        im=self.device.screenshot()
        if im.shape!=(720,1280,3):
            raise RuntimeError("Unexpected resolution")
        return im

    def step(self, action, *coords):
        """One deliberate step; inspect read() after each. No automatic confirmation."""
        im=self.read()
        check=self.read()
        if action in ("store","confirm","cancel"):
            fn={"store":store_target,"confirm":green_target,"cancel":cancel_target}[action]
            target=fn(im)
            if not target or fn(check)!=target:
                return None
            cmd=("tap",*target[-2:])
        elif action in ("tree","select"):
            x,y=coords
            if not 80<x<1200 or not 120<y<585 or (x<220 and y<390):
                return None
            if action=="tree" and (x,y) not in trees(im):
                return None
            if not all(hammer(i) for i in (im,check)):
                return None
            if cv2.absdiff(im[y-24:y+24,x-24:x+24],check[y-24:y+24,x-24:x+24]).mean()>8:
                return None
            cmd=("long_press",x,y,1800)
        elif action=="drag":
            x,y,u,v=coords
            ctrl=cancel_target(im)
            if not ctrl or ctrl!=cancel_target(check) or abs(x-ctrl[1]-74)>55 or not 85<y-ctrl[2]<265:
                return None
            if not 220<u<1100 or not 170<v<555:
                return None
            cmd=("swipe",x,y,u,v,850)
        else:
            raise ValueError(action)
        if self.execute and self.device.serial==SERIAL and PACKAGE in self.device.foreground():
            getattr(self.device,cmd[0])(*cmd[1:])
        return cmd
