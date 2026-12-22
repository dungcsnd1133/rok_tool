import unittest
from roklib import guided

class TutorialTest(unittest.TestCase):
    def test_arrow_takes_priority(self):
        i=guided.sample("range_tutorial").copy()
        self.assertEqual(guided.scout_intro(i),("guide_range",100,391))
        self.assertIsNone(guided.side(i))
        i[345:435,196:376]=0
        self.assertIsNone(guided.range_tutorial(i))
