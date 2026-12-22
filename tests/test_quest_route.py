import unittest
from roklib import iron,feather,guided,quest_loop
from roklib.auto import sample

class Route(unittest.TestCase):
    def test_separate(self):
        for name in ("iron","feather"):
            i=sample(name+"_quest")
            self.assertEqual(quest_loop.main_action(i),name)
            self.assertEqual(bool(iron.go(i)),name=="iron")
            self.assertEqual(bool(feather.go(i)),name=="feather")
        self.assertTrue(feather.node(sample("feather_tree")))
        self.assertTrue(feather.timed(sample("feather_verified")))
        self.assertFalse(feather.timed(sample("iron_offer")))
        self.assertTrue(feather.active(sample("feather_active")))
        self.assertFalse(feather.active(sample("iron_busy")))
    def test_archer(self):
        i=sample("scope_archer_live")
        self.assertEqual(guided.attack(i),("scope_barbarian",912,480))
        self.assertIsNone(guided.attack(sample("feather_tree")))

    def test_tasks(self):
        from roklib import pinned
        for key in ("heal_one","barb4"):
            i=sample("feather_quest").copy()
            i[170:218,319:662]=sample(key)
            self.assertEqual(quest_loop.main_action(i),key)
        for n in ("3","4"):
            i=sample("feather_tree").copy()
            i[:]=0
            i[327:518,109:425]=sample("barb_search"+n)
            self.assertEqual(pinned.search(i)[0],"barb_search"+n)
            i[:]=0
            i[132:535,487:897]=sample("barb_target"+n)
            self.assertEqual(pinned.enemy(i)[0],"barb_target"+n)
            i[450:535]=0
            self.assertIsNone(pinned.enemy(i))

    def test_main_reward(self):
        i=sample("quest_main15")
        self.assertFalse(quest_loop.main_changed(i,i))
        self.assertFalse(quest_loop.main_changed(i,sample("daily6")))
        self.assertTrue(quest_loop.main_changed(i,sample("feather_quest")))
        after=i.copy()
        after[215:257,932:1072]=0
        self.assertFalse(quest_loop.main_changed(i,after))
