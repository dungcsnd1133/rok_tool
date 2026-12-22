import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from roklib.campaign import campaign
from roklib.auto import sample
from roklib.work import act, reference
from dashboard import command, TASKS
from rokbot import build_parser

class SessionTest(unittest.TestCase):
    def bot(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.foreground.return_value="game/window"
        bot.max_consecutive_defeats=3
        return bot

    def run_frames(self, states, limit):
        bot=self.bot()
        # Quick deployment verifies the formation pixels, then takes a fresh frame.
        bot.capture.side_effect=[(sample("deploy18") if s=="formation" else reference(),
                                  SimpleNamespace(state=s,detail="")) for s in states]
        bot.step.side_effect=lambda img,screen: SimpleNamespace(action={
            "formation":"formation_start","defeat":"defeat_home","campaign":"campaign_start"}[screen.state])
        return campaign(bot,"game",limit,True),bot.step.call_count

    def test_campaign_entry(self):
        bot=self.bot()
        button=SimpleNamespace(x=823,y=673,score=.99)
        menu=SimpleNamespace(state="city_menu",detail="",matches={"menu_baothu":button})
        city=SimpleNamespace(state="city",detail="")
        bot.capture.side_effect=[(reference(),screen) for screen in (menu,menu,city)]
        self.assertEqual(campaign(bot,"game",1,True),"open campaign")
        bot.tap_match.assert_called_once()
        bot.step.assert_not_called()

    def test_one(self):
        self.assertEqual(self.run_frames(["formation"]*3+["unknown","victory"],1),("completed",1))

    def test_defeat_limit(self):
        self.assertEqual(self.run_frames((["formation"]*3+["defeat"]*2+["campaign"]*2)*3,5),("defeat limit",7))

    def test_change(self):
        self.assertEqual(self.run_frames(["formation","city"],1),("screen changed",0))

    def test_filter(self):
        bot=self.bot()
        bot.device.screenshot.return_value=reference()
        self.assertEqual(act(bot,"harvest-wood","game","execute"),"repeated screen")
        bot.tap.assert_called_once()
        self.assertEqual(bot.tap.call_args.args[-1],"wood")

    def test_tasks(self):
        parser=build_parser()
        for task in TASKS:
            parser.parse_args(command("emulator-5554",task)[3:])
