import unittest
from roklib.aethel import sample, action, afk

class EventTest(unittest.TestCase):
    def test_map(self):
        self.assertEqual(action(sample("aethel_bow"))[0], "aethel_claim")
        self.assertEqual(action(sample("aethel_sculpture"))[0], "aethel_statue")
        self.assertEqual(action(sample("aethel_flag"))[0], "aethel_close")

    def test_other_buttons(self):
        for name in ("aethel_afk","aethel_chest","daily6"):
            self.assertIsNone(action(sample(name)))

    def test_afk(self):
        self.assertEqual(afk(sample("aethel_afk"))[0],"claim_afk")
        self.assertEqual(afk(sample("aethel_chest"))[0],"campaign_free_chest")
        im=sample("aethel_afk").copy()
        im[555:619,520:755]=0
        self.assertIsNone(afk(im))

    def test_verified_navigation(self):
        from roklib.aethel import flag_go
        from roklib.roster import welcome
        self.assertIsNotNone(flag_go(sample("aethel_flag")))
        self.assertIsNone(flag_go(sample("aethel_bow")))
        self.assertEqual(welcome(sample("welcome_dragon"))[0],"welcome_dragon")
        self.assertIsNone(welcome(sample("aethel_afk")))
