import unittest
from roklib import guided as g, support_auto, notices
from roklib.auto import sample

class ScopeTest(unittest.TestCase):
    def test_top(self):
        self.assertEqual(g.axe(sample('scope_top')),('scope_axe',511,78))
        self.assertIsNone(g.axe(sample('scope_empty')))
        self.assertTrue(g.axe(sample('scope_board')))
    def test_npc(self):
        self.assertEqual(g.attack(sample('scope_wolf')),('scope_barbarian',912,480))
        self.assertIsNone(g.attack(sample('scope_empty')))
    def test_mail(self):
        im=sample('mail_report_header')
        self.assertEqual(support_auto._leave(im),('close_mail',1232,44))
        self.assertTrue(notices.report_header(im))
        self.assertFalse(notices.report_header(sample('scope_empty')))
