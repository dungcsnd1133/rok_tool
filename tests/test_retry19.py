import unittest
from unittest.mock import Mock,patch
from roklib import recovery,repair_event

class Retry(unittest.TestCase):
    def test_resume(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        with patch.object(recovery,"_session",side_effect=["check research","check builder","check prerequisite","upgrade unverified"]):
            self.assertEqual(recovery.supervise(bot,"game",True),"upgrade unverified")
            self.assertEqual(bot.sleep.call_count,3)

    def test_queue(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        bot.device.serial="test19"
        import subprocess
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as d,patch.object(repair_event,"OUT",Path(d)),patch.object(subprocess,"Popen") as start:
            for reason in ["check city","check city","check research"]:
                repair_event.submit(bot,reason)
            start.assert_not_called()
            reasons=sorted(e["reason"] for e in repair_event.errors(include_resolved=True))
            self.assertEqual(reasons,["check city","check research"])

    def test_bag(self):
        from roklib.auto import sample
        from roklib.inventory import close_bag
        with patch.object(recovery,"frame",return_value=sample("notice_bag2")),patch.object(recovery,"checked_tap",return_value=True) as tap:
            self.assertTrue(recovery.recover(Mock(),"game"))
            self.assertIs(tap.call_args.args[2],close_bag)
        self.assertIsNone(close_bag(sample("city6")))
