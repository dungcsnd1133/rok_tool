import unittest
from roklib.tavern import new_hero, sample

class Joan(unittest.TestCase):
    def test_confirm(self):
        im=sample("joan_intro").copy()
        self.assertEqual(new_hero(im),("new_joan",949,540))
        im[510:568,822:1078]=0
        self.assertIsNone(new_hero(im))
        self.assertIsNone(new_hero(sample("city6")))

    def test_resume(self):
        from unittest.mock import Mock,patch
        from roklib import roster,tavern
        bot=Mock(dry_run=False)
        with patch.object(tavern,"frame",side_effect=[sample("joan_intro"),sample("h1_cent")]), patch.object(tavern,"checked_tap",return_value=True), patch.object(roster,"run",return_value="city") as run:
            self.assertEqual(tavern.run(bot,"game"),"city")
            run.assert_called_once_with(bot,"game")

    def test_resume_waits_through_reveal_animation(self):
        from unittest.mock import Mock,patch
        from roklib import roster,tavern
        bot=Mock(dry_run=False)
        frames=[sample("joan_intro")]*4+[sample("h1_cent")]
        with patch.object(tavern,"frame",side_effect=frames), \
             patch.object(tavern,"checked_tap",return_value=True), \
             patch.object(roster,"run",return_value="city") as run:
            self.assertEqual(tavern.run(bot,"game"),"city")
            run.assert_called_once_with(bot,"game")

