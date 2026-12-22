import unittest

from roklib.training import plan_training, plan_research


class TrainingTests(unittest.TestCase):
    troop = ["Doanh trại", "Bộ binh", "Thời gian huấn luyện 01:20", "Huấn luyện"]
    tech = ["Học viện", "Công nghệ kinh tế", "Thời gian nghiên cứu", "Nghien cuu"]

    def test_train(self):
        self.assertEqual(plan_training(self.troop), ("train_troops", "Huấn luyện"))

    def test_upgrade(self):
        lines = self.troop[:2] + ["Thời gian nâng cấp", "Nâng cấp lính"]
        self.assertEqual(plan_training(lines), ("upgrade_troops", lines[-1]))
        self.assertIsNone(plan_training(lines[:-1] + ["Nâng cấp"]))

    def test_research(self):
        self.assertEqual(plan_research(self.tech), ("research", "Nghien cuu"))
        self.assertIsNone(plan_research(self.troop))
        self.assertIsNone(plan_training(self.tech))

    def test_reject_unsafe_or_incomplete(self):
        for fn, lines in [(plan_training, self.troop), (plan_research, self.tech)]:
            for extra in ["Đá quý", "Không đủ", "Tăng tốc", "Mua ngay",
                          "Xác nhận", lines[-1], "Đang bận"]:
                self.assertIsNone(fn(lines + [extra]))
            for i in range(len(lines)):
                self.assertIsNone(fn(lines[:i] + lines[i+1:]))
