import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from roklib.training import camp_order
from roklib.world import _target
from roklib.ocr import OCRItem

class MilitaryTrial(unittest.TestCase):
    def test_cycle(self):
        bot=SimpleNamespace()
        self.assertEqual([camp_order(bot)[1] for _ in range(5)],["stable","range","infantry","siege","stable"])
        self.assertEqual(camp_order(SimpleNamespace())[1],"stable")

    def test_map(self):
        im=np.zeros((720,1280,3),dtype=np.uint8)
        im[280:320,230:370]=(210,160,0)
        def check(*labels):
            items=[OCRItem(t,t,.96,300,300,240,290,120,20) for t in labels]
            with patch("roklib.ocr.read_text",return_value=items):
                return _target(im)
        self.assertTrue(check("MO DA CAP DO 3","TIM KIEM"))
        self.assertTrue(check("TRAM TRINH SAT","KHAM PHA"))
        self.assertIsNone(check("MO DA","TIM KIEM","DA CHIEM"))
        labels=("DA MAN CAP 2","TAN CONG","DAO QUAN RANH","THE LUC 120")
        self.assertTrue(check(*labels))
        self.assertIsNone(check(*labels[:-1]))
        self.assertIsNone(check(*labels,"NGUOI CHOI"))
        im[:]=0
        self.assertIsNone(check(*labels))
