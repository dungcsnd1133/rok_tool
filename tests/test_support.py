import unittest

from roklib.ocr import OCRItem, normalize_text
from roklib.support import decide, PREVIEW_ONLY


def panel(*words):
    return [OCRItem(word, normalize_text(word), .96, 100, 50*i+20, 50, 50*i, 100, 40)
            for i, word in enumerate(words)]


class SupportTests(unittest.TestCase):
    def test_contexts(self):
        for kind, title, info, button in (
            ("hospital", "Bệnh viện", "Thương binh", "Chữa trị"),
            ("alliance", "Trợ giúp liên minh", "Yêu cầu trợ giúp", "Giúp đỡ tất cả"),
            ("donation", "Công nghệ liên minh", "Lượt quyên góp", "Quyên góp"),
            ("daily", "Nhiệm vụ hàng ngày", "Điểm hoạt động", "Nhận"),
            ("tavern", "Quán rượu", "Rương bạc", "Mở miễn phí"),
        ):
            with self.subTest(kind=kind):
                items = panel(title, info, button)
                result = decide(items)
                self.assertEqual((result[0], *result[2:]), (kind, 100, 120))
                self.assertIsNone(decide(items[1:]))
                self.assertIsNone(decide(items + items[-1:]))
                items[-1].score = .51
                self.assertIsNone(decide(items))

    def test_preview_only(self):
        self.assertEqual(PREVIEW_ONLY, {"inventory", "donation"})
        self.assertEqual(decide(panel("Đạo cụ", "Tài nguyên", "Tăng tốc")),
                         ("inventory", "preview_inventory", 100, 20))

    def test_blockers(self):
        for extra in ("Mua", "80 đá quý", "💎", "Xác nhận", "Chìa khóa", "Bệnh viện"):
            items = panel("Quán rượu", "Rương bạc", "Mở miễn phí", extra)
            items[-1].score = .4
            self.assertIsNone(decide(items))
        self.assertIsNone(decide(panel("Quán rượu", "Rương vàng", "Miễn phí", "Mở")))
