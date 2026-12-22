"""Enumerate visible new items. No taps on Use, purchases or exchanges."""
import cv2
from .auto import sample, same

def close_bag(im):
    if not (same(im,"notice_bag2",(1092,59,1136,104)) and
            same(im,"notice_bag2",(883,589,1044,651))):
        return
    return "leave_bag",1114,82

def next_item(im, seen=()):
    if not close_bag(im):
        return
    marker=sample("notice_bag2")[302:343,164:206]
    scores=cv2.matchTemplate(im[134:595,150:752],marker,cv2.TM_CCOEFF_NORMED)
    ys,xs=(scores>.92).nonzero()
    for x,y in zip(xs,ys):
        cx,cy=int(x)+214,int(y)+205
        if cx>750 or cy>600:
            continue
        if not any(k=="preview_item" and abs(a-cx)<32 and abs(b-cy)<32 for k,a,b in seen):
            return "preview_item",cx,cy
    return "leave_bag",1114,82
