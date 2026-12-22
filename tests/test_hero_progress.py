import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from roklib.roster import sample, first_star, full_recipe, star_tutorial, talent_button, skill_button, talent_accept, talent_use

class Progress(unittest.TestCase):
    def test_stars(self):
        self.assertTrue(first_star(sample('h1_cent')))
        self.assertFalse(first_star(sample('h1_ae10')))
        for k in ('green','blue'):
            self.assertTrue(full_recipe(sample('h1_'+k+'5')))
            self.assertFalse(full_recipe(sample('h1_'+k)))

    def test_first_star_tutorial(self):
        image=np.zeros((720,1280,3),dtype=np.uint8)
        label=SimpleNamespace(score=.89,cx=986,cy=41,
                              norm="CHON VATTU NANGCAPDO SAO")
        # The real material-selection page does not match staropen: its lower
        # action area is covered/disabled while the tutorial is active.
        matched={"star3": {1,3,4,6}, "star5": {0}, "staropen": set()}
        calls=[]
        def match(_image,key,indices=None):
            calls.append((key,indices))
            return set(indices or ()) <= matched.get(key,set())
        with patch("roklib.roster.star_match",side_effect=match), \
             patch("roklib.roster.star_material",return_value="green"), \
             patch("roklib.roster.read_text",return_value=[label]):
            # The tutorial is an overlay on the green material page, so both
            # detectors legitimately match at once.
            self.assertEqual(star_tutorial(image),
                             ("star_tutorial_next",1064,656))
            self.assertNotIn("staropen", [key for key,_ in calls])
            label.norm="CHON VAT PHAM"
            self.assertIsNone(star_tutorial(image))
    def test_talent(self):
        self.assertTrue(talent_button(sample('h1_sun')))
        self.assertTrue(talent_use(sample('h1_talfield')))
        self.assertFalse(talent_accept(sample('h1_over500')))
        self.assertTrue(talent_accept(sample('h1_gatherconfirm')))
        self.assertTrue(skill_button(sample('h1_aethel')))
        self.assertFalse(skill_button(sample('h1_ae10')))
