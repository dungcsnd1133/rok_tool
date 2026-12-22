from unittest import TestCase
from roklib import speedups as s

class FastBoost(TestCase):
    def test_live(self):
        for name,left,result in [('hall8h',48245,(s.Boost(True,480),380)),('stable7m',429,(s.Boost(False,5),380))]:
            im=s.sample(name)
            self.assertEqual(s._quick_clock(im),left)
            self.assertEqual(s._fast_page(im,left),result)
            im=im.copy()
            im[350:410,872:1040]=0
            self.assertIsNone(s._fast_page(im,left))

    def test_limits(self):
        im=s.sample('hall8h')
        self.assertEqual(s._fast_page(im,28811),(s.Boost(False,5),254))
        self.assertIsNone(s._fast_page(im,305))
        im=s.sample('stable7m')
        self.assertEqual(s._fast_page(im,126),(s.Boost(False,1),254))
        self.assertIsNone(s._fast_page(im,71))
        self.assertIsNone(s._fast_page(im,3800))
