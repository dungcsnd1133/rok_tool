import unittest
from unittest.mock import patch
from roklib.quest_planner import QuestPlanner


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.plan = QuestPlanner()
        self.main = ("HOCVIEN", 8)
        self.side = ("NONGTRAI", 5)
        row = patch("roklib.quest_planner.next_building",return_value=("quest_NONGTRAI_5",1002,398))
        self.lookup = row.start()
        self.addCleanup(row.stop)

    def test_main_first(self):
        self.assertEqual(self.plan.choose(None,self.main,None,10)[1:3], self.main)
        self.lookup.assert_not_called()

    def test_waiting_or_pending(self):
        for task in ("sword_wait","campaign","blocked",None):
            self.assertEqual(self.plan.choose(None,task,None,10,paused=True)[1:3],self.side)
        self.assertEqual(self.plan.choose(None,self.main,self.main,10)[1:3],self.side)
        self.assertIsNone(self.plan.choose(None,"campaign",None,10))
        self.assertIsNone(self.plan.choose(None,"blocked",self.side,10))

    def test_backoff(self):
        self.plan.record(self.main,10,False,False)
        self.assertEqual(self.plan.choose(None,self.main,None,69)[1:3],self.side)
        self.assertEqual(self.plan.choose(None,self.main,None,70)[1:3],self.main)
        self.plan.record(self.main,70,False,False)
        self.assertEqual(self.plan.after[self.main],190)
        self.plan.record(self.main,190,True,False)
        self.assertNotIn(self.main,self.plan.failures)

    def test_hold(self):
        self.assertEqual(self.plan.choose(None,("TOATHICHINH",8),None,10,hold=True)[1:3],self.side)
