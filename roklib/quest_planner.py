"""Schedule construction from the current quest sheet. Times are monotonic."""
from .quest_loop import next_building


class QuestPlanner:
    def __init__(self):
        self.after = {}
        self.failures = {}

    def record(self, target, now, verified, side):
        # Navigation is not completion. The panel still has to match building
        # and level, and construction must be verified by the normal worker.
        if verified:
            self.failures.pop(target, None)
            delay = 180 if side else 30
        else:
            n = self.failures[target] = min(4, self.failures.get(target, 0) + 1)
            delay = 60 * 2 ** (n - 1)
        self.after[target] = now + delay

    def choose(self, sheet, primary, pending, now, *, hold=False, paused=False):
        if isinstance(primary, tuple):
            if (primary != pending and now >= self.after.get(primary, 0)
                    and not (hold and primary == ("TOATHICHINH", 8))):
                return "chính", *primary, ("quest_%s_%d" % primary, 1002, 235)
        elif primary not in (None, "blocked") and not paused:
            return None
        skip={key for key,until in self.after.items() if until>now}
        skip.update(k for k in (pending,primary) if isinstance(k,tuple))
        skip.update(("TOATHICHINH",level) for level in range(1,12))
        side = next_building(sheet, side_only=True,exclude=skip)
        if side:
            _, name, level = side[0].split("_")
            target = name, int(level)
            if (name != "TOATHICHINH" and target not in (primary, pending)
                    and now >= self.after.get(target, 0)):
                return "phụ", *target, side
        return None
