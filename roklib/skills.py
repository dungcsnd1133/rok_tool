import cv2
from .auto import same,checked_tap,frame,sample
def tutorial(im):
    # Match stable controls and allow for the moving advance arrow.
    if all(same(im,"skillintro6",b) for b in (
            (185,469,327,508),(432,474,587,498),(14,15,63,63))) and cv2.matchTemplate(
            im[625:688,1020:1096],sample("skillintro6")[640:674,1052:1082],
            cv2.TM_CCOEFF_NORMED).max()>.92:
        return "skill_tutorial",1065,655

def skills(im):
    if all(same(im,"sun_skill3",box) for box in ((528,639,628,665),(753,638,799,667),(652,476,734,501),(14,15,63,63))):
        return "leave_skills",39,40
    if all(same(im,"sun_skill2",box) for box in ((528,639,628,665),(753,638,799,667),(652,476,734,501),(14,15,63,63))):
        if same(im,"sun_skill2",(897,630,1050,676)) and same(im,"sun_skill2",(764,475,865,505)):
            return "sun_skill_next",973,651
        return "leave_skills",39,40
    if all(same(im,"sun_skill1",box) for box in ((528,639,628,665),(753,638,799,667),(897,630,1050,676),(651,476,864,501),(24,19,60,62))):
        return "sun_skill_2",973,651
    if step:=tutorial(im):
        return step
    if all(same(im,"skillhero6",box) for box in ((860,108,995,139),(981,588,1124,636),(880,478,940,532))):
        return "inspect_skills",1050,610

def run(bot,p):
    from .commander import decide
    from .auto import return_city
    if not skills(frame(bot,p)) and not checked_tap(bot,p,lambda i:decide(i,0)):
        return "skip"
    used=set()
    for _ in range(9):
        move=skills(frame(bot,p))
        if not move or (move in used and move[0]!="skill_tutorial"):
            break
        if not checked_tap(bot,p,lambda i:move if skills(i)==move else None):
            break
        used.add(move)
        if move[0]=="leave_skills":
            break
        if move[0].startswith("sun_skill"):
            bot.sleep(2)
    return "city" if return_city(bot,p) else "check skills"
