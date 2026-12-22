import unittest
from roklib import iron,quest_loop
from roklib.auto import sample

class IronTest(unittest.TestCase):
    def test_route(self):
        self.assertEqual(quest_loop.main_action(sample("iron_quest")),"iron")
        for fn,key in [(iron.go,"quest"),(iron.flask,"academy"),(iron.node,"tree"),(iron.research,"offer")]:
            self.assertTrue(fn(sample("iron_"+key)),key)

    def test_timed_only(self):
        i=sample("iron_offer").copy()
        self.assertTrue(iron.check_cost(i,iron.read_text(i)))
        self.assertFalse(iron.check_cost(i,[]))
        i[501:565,901:1061]=0
        self.assertIsNone(iron.research(i))

    def test_running(self):
        self.assertFalse(iron.active(sample("iron_tree")))
        for key in ("active","busy"):
            i=sample("iron_"+key)
            self.assertTrue(iron.active(i))
            self.assertEqual(bool(iron.help_button(i)),key=="active")
            self.assertIsNone(iron.research(i))

    def test_running_at_tree_offset(self):
        i=sample("iron_tree").copy()
        i[54:190]=sample("iron_busy")[54:190]
        self.assertTrue(iron.active(i))
        self.assertIsNone(iron.node(i))
        self.assertIsNone(iron.help_button(i))
        for x,y,r,b in ((414,138,453,171),(488,140,632,162),(573,263,704,296),
                        (740,134,862,168),(486,56,789,91)):
            wrong=i.copy()
            wrong[y:b,x:r]=0
            self.assertFalse(iron.active(wrong))

    def test_range(self):
        self.assertEqual(quest_loop.building("NANG TRUONG BAN LEN CAP 2"),("TRUONGBAN",2))
