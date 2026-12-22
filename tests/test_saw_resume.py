import unittest
from unittest.mock import Mock,patch
from roklib import academy as a

class Saw(unittest.TestCase):
    def test_proof(self):
        self.assertTrue(a.started([624500,316600,223700],[604500,296600,208700]))
        self.assertFalse(a.started([624500,316600,223700],[604500,296600,223700]))
    def test_guard(self):
        i=a.sample("saw_level3")
        self.assertEqual(a.saw_three(i),("saw_three_timed",982,522))
        self.assertIsNone(a.saw_three(a.sample("saw6")))
        for x,y in ((770,421),(981,520),(766,194),(390,540),(1090,80)):
            j=i.copy()
            j[y-9:y+9,x-10:x+10]=0
            self.assertIsNone(a.saw_three(j))
    def test_low_stock(self):
        i=a.sample("saw_level3")
        with patch("roklib.ocr.read_text",return_value=[]),patch.object(a,"frame",return_value=i),patch.object(a,"checked_tap",return_value=False) as t:
            self.assertFalse(a.resume_saw(Mock(dry_run=False),"game",i))
            self.assertEqual(t.call_args.args[2](i)[0],"close_saw")
