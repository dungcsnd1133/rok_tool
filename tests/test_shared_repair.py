import unittest
from unittest.mock import Mock,patch
from roklib import recovery,repair_event,guided
from roklib.auto import sample

class Shared(unittest.TestCase):
    def test_intro(self):
        for n,label in [(0,"hammer"),(1,"hammer"),(2,"military"),(3,"camp"),(4,"place"),(6,"advisor"),(7,"scope"),(10,"dialog")]:
            self.assertEqual(guided.scout_intro(sample("scout_intro"+str(n)))[0],"scout_"+label)
        for key in ["speedlist","city6","mil_done6","no_space6","daily6"]:
            self.assertIsNone(guided.scout_intro(sample(key)))

    def test_live_rescue(self):
        self.assertEqual(guided.rescue_go(sample("scout_rescue_live")),("scope_rescue_go",657,468))

    def test_keys(self):
        from roklib import tavern as t
        self.assertEqual(t.gold(sample("gold_owned")),("gold_key",913,604))
        self.assertIsNone(t.gold(sample("keys_empty")))
        self.assertIsNone(t.silver(sample("keys_empty")))
        self.assertIsNone(t.bulk(sample("keys_empty")))
        self.assertTrue(t.bulk(sample("silver_all15")))
        self.assertTrue(t.key_confirm(sample("key_confirm15")))
        self.assertTrue(t.confirm(sample("chest_live3")))

    def test_followup(self):
        for n,label in [(15,"scout_shelter"),(17,"scout_shelter"),(18,"scope_rescue"),(23,"scout_reward_menu"),(26,"scout_claim_marker"),(29,"scope_axe"),(30,"scope_go"),(32,"scope_barbarian")]:
            self.assertEqual(guided.scout_intro(sample("scout_intro"+str(n)))[0],label)

    def test_dispatch(self):
        for serial in ("emulator-5554","127.0.0.1:16416","127.0.0.1:16488"):
            bot=Mock(repair_enabled=True)
            bot.device.serial=serial
            bot.stop_requested.return_value=False
            with patch.object(recovery,"_session",side_effect=["check screen","completed"]),patch.object(repair_event,"submit") as send:
                recovery.supervise(bot,"game",True)
                send.assert_called_once_with(bot,"check screen")
        self.assertEqual(repair_event.device_key("127.0.0.1:16416"),"127_0_0_1_16416")

    def test_errors(self):
        bot=Mock(repair_enabled=True)
        bot.device.serial="emulator-5556"
        bot.stop_requested.return_value=False
        with patch.object(recovery,"_session",side_effect=ValueError()),patch.object(repair_event,"submit") as send:
            with self.assertRaises(ValueError):
                recovery.supervise(bot,"game",True)
            send.assert_called_once_with(bot,"exception ValueError")
