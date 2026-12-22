import unittest
from roklib import swordsman as s
from roklib.auto import sample

class Sword(unittest.TestCase):
    def test_path(self):
        self.assertTrue(s.quest(sample("sword_sheet")))
        self.assertFalse(s.quest(sample("iron_quest")))
        self.assertTrue(s.node(sample("sword_tree")))
        self.assertTrue(s.inode(sample("sword_iron_tree")))
        self.assertEqual(s.dependency(sample("sword_panel"))[0],"academy8")
        self.assertIsNone(s.timed(sample("sword_panel")))
    def test_cost(self):
        i=sample("sword_iron2").copy()
        self.assertEqual(s.costs(i)[1],[20000,20000])
        i[499:566,897:1067]=0
        self.assertIsNone(s.timed(i))

    def test_late_dependency(self):
        from unittest.mock import Mock,patch
        blank=sample("sword_panel").copy()
        blank[450:630,629:1067]=0
        loaded=sample("sword_panel")
        with patch.object(s,"frame",side_effect=[sample("sword_tree"),blank,loaded]),patch.object(s,"checked_tap",return_value=True) as tap:
            self.assertEqual(s.run(Mock(dry_run=False,stop_requested=lambda:False),"game"),"academy")
            self.assertEqual(tap.call_args.args[2](loaded)[0],"academy8")

    def test_busy(self):
        from unittest.mock import Mock,patch
        with patch.object(s,"frame",return_value=sample("iron_busy")),patch.object(s,"checked_tap",return_value=True) as tap,patch.object(s,"leave",return_value=True):
            self.assertEqual(s.run(Mock(dry_run=False,stop_requested=lambda:False),"game"),"busy")
            self.assertEqual(tap.call_count,2)

    def test_hand_over_timer(self):
        i=sample("iron_busy").copy()
        i[30:170,485:653]=0
        self.assertTrue(s.progress(i))
        i[118:184,405:478]=0
        self.assertFalse(s.progress(i))
