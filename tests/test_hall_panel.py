import cv2
import unittest

from roklib.hall_goal import panel_step
from roklib.ocr import OCRItem, read_text


class HallPanelTest(unittest.TestCase):
    def test_wrapped_alliance_center_prerequisite(self):
        image=cv2.imread("shots/regression_hall9_alliance8.png")
        self.assertIsNotNone(image)
        self.assertEqual(panel_step(image,read_text(image)),
                         ("follow","TRUNGTAMLIENMINH",863,574))

    def test_hall7_prerequisite_when_ocr_drops_level_line(self):
        """Regression for view-1018e39e: OCR missed red ``do 6``."""
        image=cv2.imread("shots/hall_requirements.png")
        self.assertIsNotNone(image)

        def item(norm,score,cx,cy):
            return OCRItem(norm,norm,score,cx,cy,cx-20,cy-10,40,20)

        items=[
            item("NANG TOA THI CHINH LEN CAP 7",.86,637,84),
            item("DI",.66,965,574),
            item("TUONGTHANHCAP",.87,965,606),
        ]
        self.assertEqual(panel_step(image,items),
                         ("follow","TUONGTHANH",965,574))

        # A missing level remains unsafe outside the one verified hall level.
        items[0]=item("NANG TOA THI CHINH LEN CAP 6",.86,637,84)
        self.assertIsNone(panel_step(image,items))

    def test_wall6_prerequisite_when_ocr_drops_level_line(self):
        """Regression for view-1018e39e: wall 6 omitted ``do 6``."""
        image=cv2.imread("shots/hall_requirements.png")

        def item(norm,score,cx,cy):
            return OCRItem(norm,norm,score,cx,cy,cx-20,cy-10,40,20)

        items=[item("NANG TUONG THANH LEN CAP 6",.86,637,84),
               item("DI",.66,965,574),
               item("NHAKETGIAOCAP",.87,965,606)]
        self.assertEqual(panel_step(image,items),
                         ("follow","NHAKETGIAO",965,574))

    def test_academy_research_speed_stat_is_not_paid_speedup(self):
        """Regression for view-1818619e and OCR variant ``NGHIEN CUIU``."""
        image=cv2.imread("shots/academy_speed_stat.png")
        self.assertIsNotNone(image)
        self.assertEqual(panel_step(image,read_text(image)),
                         ("upgrade","HOCVIEN",2,1,986,535))


if __name__ == "__main__":
    unittest.main()
