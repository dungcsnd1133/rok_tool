import unittest
from unittest.mock import Mock, patch
from roklib.hammer import card, place, sample, store_tree, space_tip, claim

class HammerTests(unittest.TestCase):
    def test_builder_timer(self):
        from types import SimpleNamespace
        from roklib.hall_goal import construction_time
        items=[SimpleNamespace(cx=668,cy=402,score=.95,norm='00 00 59')]
        im=sample('mine_busy4').copy()
        self.assertEqual(construction_time(im,items),59)
        im[380:420,550:620]=0
        self.assertEqual(construction_time(im,items),0)

    def test_quest_guards(self):
        from roklib.hammer import quests, close_quests
        daily=sample("daily6").copy()
        self.assertEqual(claim(daily),("claim_daily",1002,340))
        daily[320:360,940:1071]=0
        self.assertFalse(claim(daily))
        self.assertTrue(close_quests(daily))
        busy=sample('mine_busy4')
        self.assertTrue(quests(busy))
        self.assertFalse(claim(busy))
        im=sample('goal_quests').copy()
        self.assertTrue(close_quests(im))
        im[377:419,940:1071]=0
        self.assertFalse(claim(im))
        self.assertTrue(close_quests(im))
        im[62:105,550:726]=0
        self.assertFalse(close_quests(im))

    def test_animated_chest_and_badge(self):
        from roklib.hammer import tab_pending
        im=sample("daily6").copy()
        im[320:360,940:1071]=0
        im[148:242,305:415]=0
        im[168:198,330:356]=255
        self.assertEqual(claim(im),("daily_chest",360,198))
        im[254:277,45:69]=(0,0,230)
        self.assertTrue(tab_pending(im,"close_daily"))
        im[254:277,45:69]=0
        self.assertFalse(tab_pending(im,"close_daily"))

    def test_whitelist(self):
        for key, name in [('economy6','farm'),('military6','range')]:
            im=sample(key).copy()
            self.assertEqual(card(im)[0],name)
            im[590:638,140:390]=0
            self.assertIsNone(card(im))
        self.assertIsNone(card(sample('mil_done6')))

    def test_live_cards(self):
        for key,label in (("millcard0","sawmill"),("tradecard","trading_post"),
                          ("stablecard","stable"),("hospcard","hospital")):
            im=sample("build_"+key).copy()
            self.assertEqual(card(im),(label,266,425))
            im[590:638,140:390]=0
            self.assertIsNone(card(im))

    def test_decor_tabs_only(self):
        from roklib.hammer import decor_action
        im=sample("build_decorbase").copy()
        self.assertEqual(decor_action(im),("view_decor",155,392))
        im[344:640,176:201]=0
        self.assertEqual(decor_action(im),("close_decor",640,170))

    def test_placement(self):
        self.assertTrue(place(sample('farm_place6')))
        self.assertIsNone(place(sample('no_space6')))
        self.assertTrue(space_tip(sample('no_space6')))
        self.assertTrue(store_tree(sample('elm6')))
        self.assertTrue(claim(sample('goal_quests')))

    def test_build_continues_through_advisor_after_academy_placement(self):
        from roklib import hammer
        bot=Mock()
        # This is the exact advisor overlay that appeared after the Academy was
        # placed.  The build loop must consume it before inspecting the menu.
        menu=sample("build_decorbase").copy()
        menu[344:640,176:201]=0
        frames=[sample("scout_intro10"),menu]
        taps=[]
        def tap(_bot,_package,identify,**_kwargs):
            taps.append(identify(frames[len(taps)]))
            return True
        with patch.object(hammer,"frame",side_effect=frames), \
             patch.object(hammer,"checked_tap",side_effect=tap):
            self.assertEqual(hammer.build(bot,"game"),"menu complete")
        self.assertEqual(taps[0],("scout_dialog",1065,655))
        self.assertEqual(taps[1],("close_decor",640,170))
