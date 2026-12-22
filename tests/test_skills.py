import unittest
from roklib.skills import skills
from roklib.auto import sample

class SkillTests(unittest.TestCase):
    def test_sun(self):
        for k,kind in [('skillhero6','inspect_skills'),('sun_skill1','sun_skill_2'),('sun_skill2','sun_skill_next'),('sun_skill3','leave_skills')]:
            self.assertEqual(skills(sample(k))[0],kind)
        self.assertIsNone(skills(sample('hero_exp')))
