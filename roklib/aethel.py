"""Only collect verified free rescue rewards on the Vietnamese event map."""
import cv2
from .auto import sample, same
from .work import city_visible

def badge(i, *, ready_only=True):
    if not city_visible(i):
        return
    label=sample("aethel_label")
    if label is None:
        return
    _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(i[:300,:260],label,cv2.TM_CCOEFF_NORMED))
    if score<=.91:
        alternate=sample("aethel_city")
        if alternate is not None:
            _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(i[:300,:260],alternate,cv2.TM_CCOEFF_NORMED))
    if score>.91 and 20<x<75 and 92<y<260:
        if not ready_only:
            return "aethel_visit",x+70,y+10
        # A green check above the event label marks an available reward.
        green=cv2.inRange(i[y-50:y,x+66:x+125],(0,175,0),(150,255,155))
        if cv2.countNonZero(green)>35:
            return "aethel_ready",x+70,y-10

def on_map(i):
    return same(i,"aethel_bow",(342,14,939,65))

def action(i):
    if not on_map(i):
        return
    ref=sample("aethel_sculpture")
    if ref is not None and (cv2.matchTemplate(i[362:531,950:1130],ref[408:493,1003:1085],cv2.TM_CCOEFF_NORMED).max()>.87
            or (cv2.countNonZero(cv2.inRange(i[398:507,983:1105],(0,90,205),(88,209,255)))>750
                and cv2.matchTemplate(i[380:523,961:1120],ref[435:490,1015:1076],cv2.TM_CCOEFF_NORMED).max()>.8)):
        return "aethel_statue",1044,450
    # Free green reward below the active item. Never follow blue Go here.
    mask=cv2.inRange(i[310:690,170:827],(0,135,0),(135,255,170))
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_RECT,(13,3)))
    for contour in cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,w,h=cv2.boundingRect(contour)
        if 118<=w<=160 and 34<=h<=51 and cv2.contourArea(contour)>3500:
            return "aethel_claim",170+x+w//2,310+y+h//2
    # Each account can have a different locked item. Leave via the verified
    # close control if a blue Go button is visible on the parchment.
    if same(i,"aethel_flag",(1212,97,1250,134)):
        if flag_go(i):
            return "aethel_close",1231,118
        blue=cv2.inRange(i[266:694,100:826],(185,95,0),(255,245,100))
        for contour in cv2.findContours(blue,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
            _,_,width,height=cv2.boundingRect(contour)
            if 118<=width<=145 and 31<=height<=50 and cv2.contourArea(contour)>3450:
                return "aethel_close",1231,118

def campaign_go(i):
    if not on_map(i):
        return
    for k,n,box,x,y in (("aethel_stage25",25,(390,356,616,414),495,440),
                        ("aethel_stage40",40,(203,548,413,603),306,628)):
        if same(i,k,box) and same(i,k,(x-55,y-14,x+55,y+14)):
            return "aethel_stage"+str(n),x,y
    return flag_go(i)

def afk(i):
    if same(i,"aethel_chest",(439,16,838,64)) and same(i,"aethel_chest",(1130,416,1244,448)):
        return "campaign_free_chest",1190,431
    if (same(i,"aethel_afk",(490,62,790,103)) and same(i,"aethel_afk",(1077,64,1111,98))
            and same(i,"aethel_afk",(548,561,729,611))):
        return "claim_afk",640,586

def visit(i):
    return badge(i,ready_only=False)

def flag_go(i):
    if (on_map(i) and same(i,"aethel_flag",(475,572,683,625))
            and same(i,"aethel_flag",(522,635,642,664))):
        return "aethel_stage70",583,650
