from unittest import TestCase
from types import SimpleNamespace
import numpy as np
from roklib.recovery import repeat_count
class Stall(TestCase):
    def test_alternating(self):
        for serial,want in [('emulator-5554',3),('other',1)]:
            b=SimpleNamespace(device=SimpleNamespace(serial=serial))
            for v in [20,80,20,80,20]:
                n=repeat_count(b,'screen',np.full((720,1280,3),v,np.uint8))
            self.assertEqual(n,want)
