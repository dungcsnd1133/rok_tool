"""Shared city and tutorial steps. Never march against occupied tiles or use paid controls."""
from time import monotonic
import re
import cv2
from .auto import checked_tap
from .work import city_visible
from .ocr import read_text
from .world import decide

_GUIDE=(
    ("pilot2_age4",[[1150,36,1251,58],[209,480,388,507]],1190,47),
    ("pilot2_world42",[[1150,36,1251,58],[190,479,316,510]],1190,47),
    ("pilot2_skip4",[[626,264,685,313],[685,126,830,170]],655,288),
    ("pilot2_world4",[[372,124,900,172],[954,256,1034,295]],643,608),
    ("pilot2_world43",[[29,514,87,557],[630,395,677,435],[235,9,379,41]],58,537),
    ("pilot2_world44",[[151,514,386,546],[140,590,390,698]],266,425),
    ("pilot2_world45",[[541,94,604,159],[683,98,753,150],[530,280,769,377]],720,126),
    ("pilot2_world47",[[195,470,328,504],[209,578,800,605]],1060,654),
    ("pilot2_world48",[[594,130,721,156],[744,375,809,448]],779,410),
    ("pilot2_world49",[[485,66,798,106],[903,567,1065,614],[1002,405,1045,437]],980,588),
    ("pilot2_world50",[[610,176,665,226],[550,245,733,287]],642,202),
)

def tutorial(im):
    from .auto import same
    for key,boxes,x,y in _GUIDE:
        if all(same(im,key,box) for box in boxes):
            return key,x,y
    if cv2.countNonZero(cv2.inRange(im[473:519,750:1060],(110,55,0),(255,230,95)))>6000:
        def words(region):
            return "".join(t.norm.replace(" ","") for t in read_text(region))
        if "LINHDOTHAMMERCIA" in words(im[460:535,700:1110]) and "BOQUA" in words(im[:88,1090:]):
            return "pilot2_mercia",1190,47

def resource_action(im,stage):
    labels=read_text(im)
    if any(re.search("TAN CONG|CHIEM DONG|DA CHIEM|CHIEN DAU|KE DICH|DA MAN|DOI THU|THUONG BINH",i.norm) for i in labels):
        return
    step=decide(labels)
    if not step or step[0]!="gathering" or step[1]!=stage:
        return
    x,y=step[2:]
    if not (105<x<1175 and 100<y<680):
        return
    if cv2.countNonZero(cv2.inRange(im[y-18:y+18,x-68:x+68],(165,95,0),(255,255,130)))>1750:
        return ("gather_"+stage,x,y)

def city_matcher(directory):
    from .vision import TemplateMatcher
    class CityMatcher(TemplateMatcher):
        def get(self,name):
            tpl=super().get(name)
            # Exclude the translucent menu edge over the moving city.
            if name=="menu_baothu" and tpl is not None and tpl.shape[:2]==(78,102):
                return tpl[8:-8,8:-8]
            return tpl
    return CityMatcher(directory)

def expand_menu(img):
    from pathlib import Path
    if not city_visible(img):
        return
    matcher=city_matcher(Path(__file__).resolve().parents[1]/"templates")
    if matcher.get("menu_baothu") is None or matcher.find(img[580:],"menu_baothu",threshold=.74):
        return
    if cv2.countNonZero(cv2.inRange(img[645:685,1095:1160],(150,80,0),(255,255,145)))<850:
        return "expand_city_menu",1230,669

def collapse_menu(img):
    """Return the menu toggle only when the expanded city menu is visible."""
    from pathlib import Path
    if not city_visible(img):
        return
    matcher=city_matcher(Path(__file__).resolve().parents[1]/"templates")
    if matcher.find(img[580:],"menu_baothu",threshold=.74):
        return "collapse_city_menu",1230,669

def tick(bot,p,img):
    if bot.dry_run or p not in ("com.rok.gp.vn","com.lilithgame.roc.gp"):
        return False
    now=monotonic()
    target=tutorial(img)
    if target and now>=getattr(bot,"_guide_next",{}).get(target[0],0):
        if checked_tap(bot,p,lambda i:target if tutorial(i)==target else None):
            bot._guide_next={**getattr(bot,"_guide_next",{}),target[0]:now+15}
            return True
    if city_visible(img):
        if p in ("com.rok.gp.vn","com.lilithgame.roc.gp") and not getattr(bot,"_pilot_menu",False):
            bot.matcher=city_matcher(bot.matcher.dir)
            bot._pilot_menu=True
        if now>=getattr(bot,"_menu_next",0) and expand_menu(img):
            bot._menu_next=now+30
            if checked_tap(bot,p,expand_menu):
                return True
        if bot.device.serial=="127.0.0.1:16416" and now>=getattr(bot,"_layout_next",0):
            from .layout_pilot import run
            bot._layout_next=now+900
            return run(bot,p,execute=True)=="moved"
        return False
    if now<getattr(bot,"_resource_next",0):
        return False
    bot._resource_next=now+30
    if not resource_action(img,"gather"):
        return False
    acted=False
    for stage in ("gather","new_troop","dispatch_proposal"):
        if not checked_tap(bot,p,lambda i:resource_action(i,stage)):
            break
        acted=True
    return acted
