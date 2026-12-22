import unittest
from unittest.mock import Mock,patch
from tempfile import TemporaryDirectory
from pathlib import Path
from roklib import auto,repair_event,roster,queues,aethel,campaign

class Review(unittest.TestCase):
    def test_story(self):
        i=auto.sample("advisor_sword25").copy()
        self.assertTrue(campaign.advisor_story(i))
        i[469:523]=0
        self.assertIsNone(campaign.advisor_story(i))
        self.assertEqual(aethel.action(auto.sample("aethel_claim25"))[0],"aethel_claim")
        self.assertEqual(aethel.action(auto.sample("aethel_stage25"))[0],"aethel_close")

    def test_missing_transition(self):
        bot=Mock(fast_ui=True)
        bot.device.foreground.return_value="game/window"
        bot.stop_requested.return_value=False
        with patch.object(auto,"frame",return_value=1),patch("roklib.recovery.review_error") as report:
            self.assertFalse(auto.checked_tap(bot,"game",lambda i:("menu",1,2),ready=lambda i:False))
            report.assert_called_once()
            bot.tap.assert_called_once()

    def test_training(self):
        self.assertTrue(queues.training_confirmed((85719,65076),(73719,57076),12000))
        self.assertFalse(queues.training_confirmed((85719,65076),(85719,65076),12000))
        self.assertFalse(queues.training_confirmed(None,None,12000))

    def test_queue_evidence(self):
        bot=Mock()
        bot.device.serial="test"
        bot.stop_requested.return_value=False
        import subprocess
        with TemporaryDirectory() as tmp,patch.object(repair_event,"OUT",Path(tmp)),patch.object(subprocess,"Popen") as launch:
            for _ in range(2):
                repair_event.submit(bot,"main quest blocked",image=auto.sample("quest20"))
            launch.assert_not_called()
            self.assertEqual(len(repair_event.pending()),1)
            self.assertEqual(len(list(Path(tmp).glob("*/screen.png"))),1)
            self.assertTrue(list(Path(tmp).glob("*/report.json")))

    def test_skill_repeat(self):
        bot=Mock(dry_run=False)
        bot.stop_requested.return_value=False
        screen=auto.sample("sun_skill1")
        with patch.object(roster,"frame",return_value=screen),patch.object(roster,"skill_button",return_value=True),patch.object(roster,"checked_tap",return_value=True) as tap,patch.object(roster,"page",return_value=False),patch.object(roster,"skill_page",return_value=True),patch.object(roster,"upgrade",side_effect=[("own_sculptures_15",1,2),("own_sculptures_10",1,2),("own_sculptures_10",1,2)]),patch.object(roster,"finish_skills",return_value=True),patch("roklib.recovery.review_error") as error:
            self.assertTrue(roster.improve_skills(bot,"game"))
            self.assertEqual(tap.call_count,3)
            error.assert_called_once()

    def test_event_go(self):
        for n,k in [(25,"aethel_stage25"),(40,"aethel_stage40"),(70,"aethel_flag")]:
            im=auto.sample(k)
            self.assertEqual(aethel.campaign_go(im)[0],"aethel_stage"+str(n))
            self.assertEqual(aethel.action(im)[0],"aethel_close")
        self.assertIsNone(aethel.campaign_go(auto.sample("aethel_claim25")))

    def test_hud(self):
        from roklib.recovery import hidden_map_action,missing_hud_exit
        self.assertEqual(hidden_map_action(auto.sample("m2_no_hud_city"))[0],"missing_hud")
        self.assertIsNone(hidden_map_action(auto.sample("city6")))
        self.assertIsNone(missing_hud_exit(auto.sample("m2_no_hud_city")))
        self.assertIsNotNone(missing_hud_exit(auto.sample("m2_no_hud_exit")))

    def test_popup(self):
        from roklib.recovery import portrait_offer
        self.assertEqual(portrait_offer(auto.sample("offer_portraits"))[1:],(1114,81))
        self.assertIsNone(portrait_offer(auto.sample("advisor_vip")))
        self.assertTrue(campaign.advisor_story(auto.sample("advisor_vip")))
