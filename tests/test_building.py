import unittest

from roklib.building import plan_building


class BuildingTests(unittest.TestCase):
    panel = ["Tòa thị chính", "Cấp 7", "Thời gian xây dựng", "Nâng cấp"]

    def test_original_button(self):
        self.assertEqual(plan_building(self.panel), ("building_upgrade", "Nâng cấp"))
        self.assertEqual(plan_building(["Nong trai Lv.3", "00:01:32", "NANG CAP"]),
                         ("building_upgrade", "NANG CAP"))

    def test_blocked(self):
        for extra in ("Đá quý", "Mua", "Nâng cấp ngay", "Nâng cấp", "Tăng tốc",
                      "Học viện", "Không đủ gỗ", "Thợ xây bận", "Xác nhận",
                      "💎 10", "Thuê", "Yêu cầu"):
            with self.subTest(extra=extra):
                self.assertIsNone(plan_building(self.panel + [extra]))

    def test_missing_context(self):
        for index in range(len(self.panel)):
            self.assertIsNone(plan_building(self.panel[:index] + self.panel[index+1:]))
        self.assertIsNone(plan_building(["Xây dựng", "Sở hữu 2 nông trại"]))
