"""Verified guild onboarding and manual help. No membership changes or store taps."""
from .auto import same,checked_tap,frame

def target(i):
    def matches(key,*boxes):
        return all(same(i,key,box) for box in boxes)
    if matches('guild_help',(497,38,783,73),(1098,38,1136,74)):
        if matches('guild_help',(551,624,729,677)):
            return 'guild_help_all',640,650
        return 'guild_close_help',1116,56
    if not matches('guild_panel',(555,25,728,61),(1098,25,1133,62)):
        return
    if matches('guild_advisor',(951,466,1082,508),(190,653,703,681)):
        return 'guild_advisor',1063,657
    for key,box,x,y in [('intro',(556,462,817,512),660,485),
                        ('functions',(186,427,464,489),351,460),
                        ('tabs',(163,218,468,327),323,248)]:
        if matches('guild_'+key,box):
            return 'guild_tip_'+key,x,y
    if matches('guild_panel',(557,368,635,442),(838,526,946,628),(1002,388,1082,479)):
        if matches('guild_panel',(1077,356,1095,372)):
            return 'guild_help_panel',1043,410
        return 'guild_close',1116,44

def resume(bot,p):
    seen=set()
    for _ in range(10):
        action=target(frame(bot,p))
        if not action:
            return bool(seen)
        if action in seen:
            if action[0]=='guild_help_all':
                action=('guild_close_help',1116,56)
            elif action[0]=='guild_help_panel':
                action=('guild_close',1116,44)
            else:
                return False
        def check(i):
            current=target(i)
            if current==action or (current and (current[0],action[0]) in
                (('guild_help_all','guild_close_help'),('guild_help_panel','guild_close'))):
                return action
        if not checked_tap(bot,p,check):
            return False
        seen.add(action)
        if action[0]=='guild_close':
            return True
    return False
