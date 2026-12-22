import unittest,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
from roklib import guild,revision,recovery
from roklib.auto import sample
from roklib.hall_goal import panel_step
from roklib.ocr import OCRItem

class Rollout(unittest.TestCase):
    def test_revision(self):
        with tempfile.TemporaryDirectory() as d,patch.object(revision,'MARK',Path(d)/'checked'):
            self.assertFalse(revision.ready('old'))
            current=revision.revision()
            self.assertFalse(revision.publish('not-tested'))
            self.assertTrue(revision.publish(current))
            self.assertTrue(revision.ready('old'))
            self.assertFalse(revision.ready(current))

    def test_retry_boundary(self):
        bot=Mock(loaded_revision='old',repair_enabled=False)
        bot.stop_requested.return_value=False
        with patch.object(recovery,'_session',return_value='check screen'),patch.object(revision,'ready',return_value=True):
            self.assertEqual(recovery.supervise(bot,'game',True),'reload_verified')
        with patch.object(recovery,'_session',return_value='upgrade unverified'),patch.object(revision,'ready',return_value=True):
            self.assertEqual(recovery.supervise(bot,'game',True),'upgrade unverified')

    def test_invite(self):
        im=sample('invitation_wall_m2').copy()
        self.assertEqual(recovery.invite(im),('dismiss_invitation',875,133))
        im[110:150,850:900]=0
        self.assertIsNone(recovery.invite(im))

    def test_guild(self):
        self.assertEqual(guild.target(sample("guild_help")),("guild_help_all",640,650))
        self.assertIsNone(guild.target(sample("city6")))
        self.assertEqual(guild.target(sample('guild_panel'))[0],'guild_help_panel')

    def test_wall(self):
        def item(n,score,x,y):
            return OCRItem(n,n,score,x,y,x-20,y-10,40,20)
        items=[item('NANG TOA THI CHINH LEN CAP 7',.86,637,84),item('DI',.66,965,574),item('TUONGTHANHCAP',.87,965,606)]
        self.assertEqual(panel_step(sample("hall_requirements"),items),("follow","TUONGTHANH",965,574))
