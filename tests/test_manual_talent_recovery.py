import unittest
from unittest.mock import Mock, patch
from contextlib import redirect_stdout
from io import StringIO
import dashboard, rokbot
from roklib import recovery, auto, roster

class TalentRecoveryTests(unittest.TestCase):
    """An interrupted talent flow must be safely left, not stop AUTO for manual work."""

    def simulate(self, img, serial="127.0.0.1:16416"):
        bot=Mock(dry_run=False)
        bot.stop_requested.return_value=False
        bot.device.serial=serial
        bot.device.foreground.return_value="game/window"
        args=dashboard.command(serial,"hall10","execute")[3:]
        with patch.object(rokbot,"make_bot",return_value=(bot,None,None)), \
             patch.object(rokbot,"load_config",return_value={"package":"game"}), \
             patch.dict("os.environ",{"ROK_MUMU_SDK":"0"}), \
             patch.object(recovery,"frame",return_value=img), \
             patch.object(recovery,"checked_tap",return_value=True) as tap, \
             patch.object(recovery,"report_error") as report, \
             patch("roklib.hall_goal.run_goal",return_value="completed") as goal, \
             redirect_stdout(StringIO()) as output:
            code=rokbot.main(args)
        bot.device.shell.assert_not_called()
        bot.tap.assert_not_called()
        report.assert_not_called()
        return code,output.getvalue(),tap,goal

    def test_confirmation_cancels_instead_of_stopping(self):
        for name in ("m2_talent_confirm","talent_ten","h1_talfield","h1_gatherconfirm"):
            with self.subTest(name=name):
                code,log,tap,goal=self.simulate(auto.sample(name))
                self.assertEqual(code,0)
                tap.assert_called_once()
                # The recovery identifiers are the cancel/exit controls, never XÁC NHẬN/DÙNG.
                target=tap.call_args.args[2](auto.sample(name))
                self.assertTrue(target[0] in ("cancel_plan","cancel_preview","exit_talents"),target)
                self.assertNotIn(target[1:],((815,509),(1200,688)))
                goal.assert_called_once()

    def test_real_device2_dialog_taps_huy(self):
        img=auto.sample("m2_talent_confirm")
        code,log,tap,goal=self.simulate(img)
        self.assertEqual(code,0)
        self.assertEqual(tap.call_args.args[2](img),("cancel_plan",477,506))
        self.assertEqual(tap.call_args.args[2](img)[1:],(477,506))

    def test_unrelated(self):
        code,log,tap,goal=self.simulate(auto.sample("city6"))
        self.assertEqual(code,0)
        tap.assert_not_called()
        goal.assert_called_once()

    def test_no_manual_stop_gate_remains(self):
        self.assertFalse(hasattr(recovery,"_ManualTalentCheck"))
        import inspect
        source=inspect.getsource(recovery.recover)
        self.assertNotIn("Dừng AUTO",source)
        self.assertNotIn("127.0.0.1:16416",source)
        self.assertNotIn("talent_accept",source)
        self.assertIn("talent_recovery",source)
        self.assertIsNone(roster.talent_recovery(auto.sample("city6")))
