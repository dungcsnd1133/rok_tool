from .auto import checked_tap,same
from .hammer import hammer

def review(bot,p,key):
    if key=="free":
        return checked_tap(bot,p,lambda i:("free_daily",1140,159) if same(i,"dailyshop6",(267,70,781,122)) and same(i,"dailyshop6",(1074,139,1204,182)) else None)
    x,y={"offers":(1134,85),"events":(1220,85),"items":(824,667),"mail":(1129,667),"vip":(137,66)}[key]
    def identify(im):
        if hammer(im) and same(im,"red6",(x-16,y-14,x+16,y+14)):
            return key,x,y
    return checked_tap(bot,p,identify)
