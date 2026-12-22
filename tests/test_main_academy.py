import unittest
from roklib.quest_loop import building

class MainAcademy(unittest.TestCase):
    def test_main_quest_wording(self):
        for owner in ("CUABAN", "CUA NGAI", ""):
            self.assertEqual(building(f"NANGCAP HOCVIEN {owner} LEN CAP5"), ("HOCVIEN", 5))
        self.assertIsNone(building("NANGCAP HOCVIEN CUABAN LEN CAP50"))
