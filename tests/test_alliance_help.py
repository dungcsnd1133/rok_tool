import unittest
from roklib.hall_goal import alliance_request, sample

class AllianceHelp(unittest.TestCase):
    def test_request_only_near_builder(self):
        im=sample("wall_help").copy()
        self.assertEqual(alliance_request(im),("request_alliance_help",964,257))
        im[237:277,944:984]=0
        self.assertIsNone(alliance_request(im))
        self.assertIsNone(alliance_request(sample("speedlist")))
        self.assertIsNone(alliance_request(sample("camp_wall")))
