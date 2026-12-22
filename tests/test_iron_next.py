import unittest
from roklib import iron
from unittest.mock import patch,Mock

class NextPanel(unittest.TestCase):
    def test_separate(self):
        i=iron.sample("iron_next").copy()
        self.assertFalse(iron.offer(i))
        self.assertIsNone(iron.research(i))
        self.assertEqual(iron.next_panel(i),("close_iron_level_two",1091,82))
        self.assertIsNone(iron.next_panel(iron.sample("iron_offer")))
        i[65:100,1076:1108]=0
        self.assertIsNone(iron.next_panel(i))
    def test_exit(self):
        from roklib import academy
        b=Mock()
        def tap(bot,p,identify,ready):
            i=iron.sample("iron_next" if not clicks else "iron_tree")
            clicks.append(identify(i))
            return ready(iron.sample("iron_tree")) if len(clicks)==1 else True
        clicks=[]
        with patch.object(iron,"checked_tap",tap),patch.object(iron,"frame",return_value=iron.sample("iron_tree")):
            self.assertTrue(iron.exit_next(b,"game"))
            self.assertEqual([x[0] for x in clicks],["close_iron_level_two","leave_iron"])
