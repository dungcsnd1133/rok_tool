import unittest
from unittest.mock import patch
from roklib import roster,tavern
from roklib.auto import sample

class RosterTests(unittest.TestCase):
    def test_guided(self):
        self.assertEqual(roster.guided_stars(sample("guided_empty"))[0],"guided_select")
        im=sample("guided_six").copy()
        self.assertEqual(roster.guided_stars(im)[0],"guided_promote_600")
        im[561:611,359:402]=0
        self.assertIsNone(roster.guided_stars(im))

    def test_level_18(self):
        from types import SimpleNamespace
        item=SimpleNamespace(cx=943,cy=257,score=.79,norm="CAP DO 10 18")
        with patch.object(roster,"read_text",return_value=[item]):
            self.assertEqual(roster.level(sample("roster6")),(10,18))

    def test_nonstandard_star_cap(self):
        """Regression for Sarka displaying level 10/13."""
        from types import SimpleNamespace
        item=SimpleNamespace(cx=943,cy=257,score=.88,norm="CAP DO 10 13")
        with patch.object(roster,"read_text",return_value=[item]), \
             patch.object(roster,"page",return_value=True):
            self.assertEqual(roster.level(sample("roster6")),(10,13))

    def test_star_stock_falls_back_to_full_frame_ocr(self):
        """Regression for the material overlay where the stock reads 18."""
        from types import SimpleNamespace
        import numpy as np
        image=np.zeros((720,1280,3),dtype=np.uint8)
        stock=SimpleNamespace(cx=1184,cy=181,score=.66,norm="18")
        with patch.object(roster,"read_text",side_effect=[[],[stock]]):
            self.assertEqual(roster.star_stock(image),18)

    def test_star_stock_fallback_rejects_other_counters(self):
        from types import SimpleNamespace
        import numpy as np
        image=np.zeros((720,1280,3),dtype=np.uint8)
        resource=SimpleNamespace(cx=1213,cy=24,score=.9,norm="18")
        with patch.object(roster,"read_text",side_effect=[[],[resource]]):
            self.assertIsNone(roster.star_stock(image))

    def test_cap(self):
        from unittest.mock import Mock
        bot=Mock(dry_run=False)
        with patch.object(roster,'frame'),patch.object(roster,'level',return_value=(20,20)),patch.object(roster,'checked_tap') as tap:
            self.assertEqual(roster.raise_to_cap(bot,'game'),(20,20))
            tap.assert_not_called()

    def test_continue_beyond_ten(self):
        from unittest.mock import Mock
        bot=Mock(dry_run=False)
        with patch.object(roster,'frame',return_value=sample('xp8')),patch.object(roster,'level',side_effect=[(10,20),(11,20)]),patch.object(roster,'checked_tap',return_value=True) as tap:
            self.assertEqual(roster.raise_to_cap(bot,'game'),(11,20))
            self.assertEqual(tap.call_args_list[1].args[2],roster.book)

    def test_no_progress_stops(self):
        from unittest.mock import Mock
        bot=Mock(dry_run=False)
        with patch.object(roster,'frame',return_value=sample('xp8')),patch.object(roster,'level',return_value=(3,10)),patch.object(roster,'checked_tap',return_value=True) as tap:
            roster.raise_to_cap(bot,'game')
            self.assertEqual([c.args[2] for c in tap.call_args_list],[roster.xp,roster.book,roster.close_book])

    def test_xp_open_retries_only_while_commander_page_remains(self):
        from unittest.mock import Mock
        bot=Mock(dry_run=False)
        image=sample("roster6")
        with patch.object(roster,"frame",return_value=image), \
             patch.object(roster,"level",side_effect=[(3,10),(3,10)]), \
             patch.object(roster,"page",return_value=True), \
             patch.object(roster,"xp",return_value=("open_experience",1213,292)), \
             patch.object(roster,"checked_tap",side_effect=[False,False]) as tap:
            self.assertEqual(roster.raise_to_cap(bot,"game"),(3,10))
            self.assertEqual(tap.call_count,2)

    def test_common_promotion_advances_first_visit_tutorial(self):
        from unittest.mock import Mock
        bot=Mock(dry_run=False)
        image=sample("h1_cent")
        with patch.object(roster,"frame",return_value=image), \
             patch.object(roster,"star_material",return_value=None), \
             patch.object(roster,"star_page",return_value=False), \
             patch.object(roster,"checked_tap",side_effect=[True,True,False,False]) as tap:
            self.assertTrue(roster.promote_common(bot,"game"))
            self.assertIs(tap.call_args_list[0].args[2],roster.first_star)
            self.assertIs(tap.call_args_list[1].args[2],roster.star_tutorial)

    def test_pages(self):
        self.assertEqual(len(roster.slots(sample('four_slots'))),4)
        self.assertFalse(roster.page(sample('roster4')))
        self.assertTrue(tavern.new_hero(sample('new_centurion')))
        self.assertFalse(tavern.new_hero(sample('dailyshop6')))
        for name in ('roster6','lance6'):
            self.assertEqual(len(roster.slots(sample(name))),3)
            self.assertTrue(roster.xp(sample(name)))
        self.assertEqual(roster.book(sample('xp8')),("quick_level",977,300))
        disabled=sample('xp8').copy()
        disabled[270:333,887:1069]=0
        self.assertIsNone(roster.book(disabled))
        self.assertFalse(roster.book(sample('dailyshop6')))

    def test_generic_commander_reveal(self):
        """Regression for Boudica/green reveals (view-510c34f)."""
        from types import SimpleNamespace
        import numpy as np
        image=np.zeros((720,1280,3),dtype=np.uint8)
        labels=[SimpleNamespace(norm="BOUDICA",score=.94,cx=842,cy=171),
                SimpleNamespace(norm="XAC NHAN",score=.91,cx=949,cy=540)]
        with patch.object(tavern,"read_text",return_value=labels):
            self.assertEqual(tavern.new_hero(image),
                             ("new_commander",949,540))
        # A generic confirmation without a commander name is not actionable.
        with patch.object(tavern,"read_text",return_value=labels[1:]):
            self.assertIsNone(tavern.new_hero(image))

    def test_owned_only(self):
        self.assertTrue(roster.upgrade(sample('lance_skill')))
        self.assertFalse(roster.upgrade(sample('sun_skill3')))
        self.assertFalse(roster.upgrade(sample('locked6')))

    def test_skill_page_ignores_commander_and_unrendered_bottom_strip(self):
        im=sample("h1_aeskill").copy()
        im[300:430,560:720]=0
        im[680:720,:660]=0
        self.assertTrue(roster.skill_page(im))
        self.assertEqual(roster.skill_exit(im),("leave_skills",40,40))

    def test_summon(self):
        self.assertFalse(roster.summon(sample('locked6')))
        with patch('roklib.roster.ratio',return_value=(10,10)):
            self.assertTrue(roster.summon(sample('locked6')))
            self.assertFalse(roster.summon(sample('roster6')))

    def test_summon_pass_covers_more_than_four_candidates(self):
        """Regression for a fresh roster with six summonable commanders."""
        with patch.object(roster,"candidates",return_value=[(1,1)]*6):
            self.assertEqual(roster.candidate_attempts(sample("roster6")),6)
        with patch.object(roster,"candidates",return_value=[(1,1)]*20):
            self.assertEqual(roster.candidate_attempts(sample("roster6")),12)

    def test_chests(self):
        from roklib.hall_goal import find_hall
        self.assertEqual(find_hall(sample("night4"))[0],"select_hall")
        self.assertEqual(tavern.silver(sample('key_count1'))[0],'silver_key')
        zero=sample('key_count1').copy()
        zero[18:39,994:1012]=0
        self.assertIsNone(tavern.silver(zero))
        self.assertEqual(tavern.free(sample('tavern_free6'))[1],409)
        self.assertFalse(tavern.free(sample('silver_key')))
        self.assertTrue(tavern.silver(sample('silver_key')))
        self.assertTrue(tavern.confirm(sample('tavern_result6')))
        self.assertFalse(tavern.silver(sample('dailyshop6')))
        self.assertFalse(tavern.free(sample('dailyshop6')))
