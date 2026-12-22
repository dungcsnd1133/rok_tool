import unittest
from unittest.mock import Mock,patch
import web_server as web

class Reconnect(unittest.TestCase):
    def test_boot_change(self):
        p=Mock(args=["rokbot.py","--serial","127.0.0.1:16416"])
        p.poll.return_value=None
        with patch.dict(web.jobs,{"old":(p,"hall10")},clear=True),patch.dict(web.reports,{"old":{"speedups":True}},clear=True):
            web.reconcile({"127.0.0.1:16416":"new","emulator-5556":"new"})
            self.assertEqual(list(web.jobs),["new"])
            self.assertIs(web.jobs["new"][0],p)
            self.assertTrue(web.reports["new"]["speedups"])
