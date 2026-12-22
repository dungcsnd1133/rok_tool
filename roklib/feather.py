from . import iron as h
from .auto import checked_tap,frame,same,sample
import cv2

def go(i):
    if h.objective(i)=="feather" and same(i,"feather_quest",(943,217,1066,252)):
        return "feather_quest",1002,235

def node(i):
 if h.same(i,'feather_tree',(494,58,786,90)):
  t=h.sample('feather_tree')[378:407,580:692]
  _,peak,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(i[150:630,260:970],t,cv2.TM_CCOEFF_NORMED))
  if peak>.9:
   return "feather_node",260+x-52,150+y+14

def offer(i):
    return h.matches(i,"feather_offer",(533,64,748,106),(315,230,479,394),(1076,65,1108,100)) and h.level_matches(i,"feather_offer")

def timed(i):
    if offer(i) and h.matches(i,"feather_offer",(914,505,1057,531),(912,538,941,561),(746,407,829,436),(912,403,941,441)):
        return "feather_timed",982,524

def run(bot,p):
    from .queues import same_stock
    from .recovery import review_error
    if bot.dry_run or bot.stop_requested():
        return False
    if active(frame(bot,p)):
        return finish(bot,p)
    for action,ready in ((go,h.flask),(h.flask,node),(node,offer)):
        if offer(frame(bot,p)):
            break
        if not checked_tap(bot,p,action,ready=ready):
            return False
    for _ in range(10):
        i=frame(bot,p)
        if timed(i) and same(i,"feather_offer",(943,408,1012,437)) and h.check_cost(i,h.read_text(i)):
            if checked_tap(bot,p,lambda j:timed(j) if same_stock(i,j) else None,initial=i,ready=active):
                return finish(bot,p)
        bot.sleep(.2)
    review_error(bot,"feather cost or offer",frame(bot,p))
    return False


def active(i):
    ref=sample("feather_active")
    return h.matches(i,"feather_active",(490,55,786,94),(1098,54,1132,90),(416,134,453,169)) and cv2.matchTemplate(i[140:162,501:630],ref[140:162,501:630],cv2.TM_CCOEFF_NORMED).item()>.72

def help_button(i):
    if active(i) and same(i,"feather_active",(741,135,858,165)):
        return "feather_help",800,150

def finish(bot,p):
    if not active(frame(bot,p)):
        return False
    bot.log("Gắn lông chim · đã thấy đồng hồ nghiên cứu, quay lại nhận thưởng.")
    if help_button(frame(bot,p)):
        checked_tap(bot,p,help_button,ready=lambda j:active(j) and not help_button(j))
    from .speedups import research as boost_research
    boost_research(bot,p)
    return checked_tap(bot,p,lambda j:("leave_feather",1116,70) if active(j) else None,ready=h.city_visible)
