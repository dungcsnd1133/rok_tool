import unittest
from types import SimpleNamespace
from roklib.quest_loop import descriptions,reward,sample
from roklib.queues import enough

class QuestLoopTests(unittest.TestCase):
    def test_verified_claim_survives_incomplete_second_tab_scan(self):
        from roklib.hammer import reward_scan_result
        self.assertEqual(reward_scan_result(1),1)
        self.assertEqual(reward_scan_result(0,True),0)
        self.assertEqual(reward_scan_result(0),-1)

    def test_side_only(self):
        from roklib.quest_loop import next_building
        self.assertEqual(next_building(sample("quest20"),side_only=True)[0],"quest_THAPCANH_2")
        candidate=next_building(sample("store_quest4"),side_only=True)
        self.assertTrue(candidate is None or candidate[2]!=235)

    def test_exit_formation(self):
        from roklib.recovery import formation_exit
        self.assertEqual(formation_exit(sample("deploy19"))[0],"leave_formation")
        im=sample("leave_formation23").copy()
        self.assertEqual(formation_exit(im)[0],"confirm_leave_formation")
        im[307:358,438:842]=0
        self.assertIsNone(formation_exit(im))
        for key in ("city6","battle18","daily_horse","speedlist"):
            self.assertIsNone(formation_exit(sample(key)))

    def test_battle_controls(self):
        from roklib.campaign import quick_deploy,battle_control
        for name in ("deploy18","deploy19"):
            self.assertEqual(quick_deploy(sample(name))[0],"quick_deploy")
        self.assertEqual(battle_control(sample("battle18"))[0],"lightning_on")
        self.assertEqual(battle_control(sample("bolt18"))[0],"speed_x2")
        changed=sample("bolt18").copy()
        changed[640:662,1214:1231]=0
        self.assertIsNone(battle_control(changed))
        self.assertIsNone(battle_control(sample("deploy19")))
        self.assertIsNone(quick_deploy(sample("battle18")))

    def test_main_before_secondary(self):
        from roklib.quest_loop import main_action
        self.assertEqual(main_action(sample("quest20")),"campaign")
        self.assertEqual(main_action(sample("quest_main15")),"reward")
        self.assertEqual(main_action(sample("store_quest4")),("NHAKHO",4))
        self.assertIsNone(main_action(sample("daily_horse")))

    def test_dynamic_buildings(self):
        from roklib.quest_loop import building,next_building
        self.assertEqual(building("NANG NONG TRAI LEN CAP 5"),("NONGTRAI",5))
        self.assertIsNone(building("NANG NONG TRAI LEN CAP 11"))
        self.assertIsNone(building("MUA DA QUY"))
        self.assertEqual(next_building(sample("quest20"))[0],"quest_THAPCANH_2")
        self.assertEqual(next_building(sample("store_quest4"))[0],"quest_NHAKHO_4")
        self.assertIsNone(next_building(sample("daily_horse")))

    def test_generic_research_main_objective(self):
        from unittest.mock import patch
        import numpy as np
        from roklib.quest_loop import main_action
        item=SimpleNamespace(norm="BAT DAU NGHIEN CUU CONG NGHE 1",
                             score=.9,cx=447,cy=207,x=322)
        with patch("roklib.quest_loop.close_quests",return_value=("close_quests",1091,82)), \
             patch("roklib.quest_loop.claim",return_value=None), \
             patch("roklib.pinned.identify",return_value=None), \
             patch("roklib.iron.objective",return_value=None), \
             patch("roklib.quest_loop.read_text",return_value=[item]):
            self.assertEqual(main_action(np.zeros((720,1280,3),dtype=np.uint8)),
                             "technology")

    def test_named_research_main_objective(self):
        from unittest.mock import patch
        import numpy as np
        from roklib.quest_loop import main_action
        item=SimpleNamespace(norm="NGHIEN CUU CONG NGHE KIEM SI",
                             score=.9,cx=441,cy=207,x=322)
        with patch("roklib.quest_loop.close_quests",return_value=("close_quests",1091,82)), \
             patch("roklib.quest_loop.claim",return_value=None), \
             patch("roklib.pinned.identify",return_value=None), \
             patch("roklib.iron.objective",return_value=None), \
             patch("roklib.quest_loop.read_text",return_value=[item]):
            self.assertEqual(main_action(np.zeros((720,1280,3),dtype=np.uint8)),
                             "technology")

        item.norm="BAT DAU NGHIEN CTU CONG NGHE 1"
        with patch("roklib.quest_loop.close_quests",return_value=("close_quests",1091,82)), \
             patch("roklib.quest_loop.claim",return_value=None), \
             patch("roklib.pinned.identify",return_value=None), \
             patch("roklib.iron.objective",return_value=None), \
             patch("roklib.quest_loop.read_text",return_value=[item]):
            self.assertEqual(main_action(np.zeros((720,1280,3),dtype=np.uint8)),
                             "technology")
    def test_rows(self):
        for key,y in (("quest20",130),("daily_horse",264)):
            self.assertIsNone(reward(sample(key)))
            self.assertEqual(len(descriptions(sample(key),y)),3)

    def test_moved_claim(self):
        im=sample("daily_horse").copy()
        im[450:490,940:1071]=sample("daily6")[320:360,940:1071]
        self.assertEqual(reward(im),("claim_row",1005,470))
        self.assertIsNone(reward(sample("wall_help")))

    def test_stock(self):
        items=[SimpleNamespace(norm="145 4K",cx=x,cy=21,score=.88) for x in [847,970]]
        self.assertTrue(enough(items,2500))
        items[0].norm="54 9K"
        self.assertFalse(enough(items,2500))
