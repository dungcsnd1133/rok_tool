import unittest
from roklib.care import hospital,heal,sample
from roklib.work import scan

class CareTests(unittest.TestCase):
    def test_city(self):
        im=sample("care6")
        self.assertEqual(hospital(im)[0],"hospital")
        self.assertEqual(hospital(sample("healed24"))[0],"collect_healed")
        self.assertEqual(len(scan(im)[0]),4)
        self.assertIsNone(hospital(sample("heal24")))

    def test_button(self):
        im=sample("heal24").copy()
        self.assertEqual(heal(im),("heal",954,569))
        im[501:511,690:705]=(0,0,255)
        self.assertIsNone(heal(im))
        self.assertIsNone(heal(sample("care6")))
