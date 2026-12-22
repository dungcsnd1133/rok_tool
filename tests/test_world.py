import unittest

from roklib.ocr import OCRItem, normalize_text
from roklib.world import decide


def frame(*labels):
    return [OCRItem(s, normalize_text(s), 0.95, 30, y, 10, y-5, 40, 10)
            for y, s in enumerate(labels, 20)]


class WorldTests(unittest.TestCase):
    def test_single_step(self):
        for title, category, steps in (
            ("Trại trinh sát", "scout", [("Khám phá", "explore"),
                                          ("Gửi trinh sát", "dispatch_proposal")]),
            ("Làng bộ lạc", "village", [("Ghé thăm", "visit"), ("Nhận", "claim")]),
            ("Hang động bí ẩn", "cave", [("Điều tra", "investigate")]),
            ("Dã man cấp 2", "barbarian", [("Tìm kiếm", "search"),
                                           ("Tấn công", "attack_proposal"),
                                           ("Hành quân", "dispatch_proposal")]),
            ("Mỏ vàng", "gathering", [("Tìm kiếm", "search"), ("Thu thập", "gather"),
                                       ("Đạo quân mới", "new_troop"),
                                       ("Xuất quân", "dispatch_proposal")]),
        ):
            for label, action in steps:
                with self.subTest(title=title, label=label):
                    self.assertEqual(decide(frame(title, label)), (category, action, 30, 21))

    def test_unsafe_or_ambiguous(self):
        for labels in [
            ("Hành quân",), ("Dã man", "Tấn công", "Mua thêm đá quý"),
            ("Mỏ đá", "Thu thập", "Đã bị chiếm"), ("Mỏ đá", "Dã man", "Tìm kiếm"),
            ("Hang động", "Khám phá", "Khám phá"), ("Làng bộ lạc", "Tấn công"),
            ("Dã man", "Tấn công", "Tập kết"), ("Mỏ vàng", "Xác nhận", "Hành quân"),
        ]:
            self.assertIsNone(decide(frame(*labels)), labels)
        for idx in (0, 1):
            items = frame("Dã man", "Tấn công")
            items[idx].score = 0.6
            self.assertIsNone(decide(items))
