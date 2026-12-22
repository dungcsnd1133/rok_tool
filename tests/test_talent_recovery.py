import unittest
from types import SimpleNamespace
from unittest.mock import patch
from roklib.auto import sample
from roklib.roster import talent_accept, talent_cancel, talent_exit, talent_plan, talent_recovery, talent_use

class TalentRecovery(unittest.TestCase):
    def test_ten(self):
        i=sample("talent_ten").copy()
        self.assertTrue(talent_plan(i))
        self.assertEqual(talent_exit(i),("exit_talents",40,40))
        i[:64,:80]=0
        self.assertIsNone(talent_exit(i))

    def test_pulsing_recommended_button_uses_verified_text(self):
        i=sample("talent_ten").copy()
        i[636:688,1055:1239]=0
        labels=[SimpleNamespace(norm="TAI NANG",score=.60,cx=1148,cy=650),
                SimpleNamespace(norm="KHUYEN NGHI",score=.9,cx=1148,cy=680)]
        with patch("roklib.roster.read_text",return_value=labels), \
             patch("roklib.roster.talent_page",return_value=True):
            self.assertEqual(talent_plan(i),("recommend",1146,664))
            # Recovery must never re-open the recommended plan by itself.
            self.assertEqual(talent_recovery(i),("exit_talents",40,40))

    def test_confirmation_dialog_is_cancelled_not_confirmed(self):
        """The real device-2 dialog: HỦY is verified, never tap XÁC NHẬN."""
        i=sample("m2_talent_confirm")
        self.assertEqual(talent_accept(i),("apply_free_plan",815,509))
        self.assertEqual(talent_cancel(i),("cancel_plan",477,506))
        self.assertEqual(talent_recovery(i),("cancel_plan",477,506))
        self.assertNotEqual(talent_recovery(i)[1:],(815,509))

    def test_confirmation_dialog_of_other_plans_also_cancels(self):
        for name in ("h1_gatherconfirm","h1_fieldconfirm","h1_talconfirm","h1_peaceconfirm"):
            with self.subTest(name=name):
                i=sample(name)
                self.assertEqual(talent_recovery(i),("cancel_plan",477,506))

    def test_preview_is_cancelled_then_page_exits(self):
        for name in ("talent_ten","h1_talfield","h1_peace"):
            with self.subTest(name=name):
                i=sample(name)
                # Never auto-apply a plan during recovery, even when DÙNG is visible.
                self.assertNotEqual(talent_recovery(i)[0],"use_plan")
                self.assertNotEqual(talent_recovery(i)[0],"apply_free_plan")
        self.assertEqual(talent_recovery(sample("h1_talfield")),("cancel_preview",1061,688))
        self.assertEqual(talent_recovery(sample("talent_ten")),("exit_talents",40,40))

    def test_gathering_preview_uses_semantic_use_button(self):
        labels=[SimpleNamespace(norm="TAI NANG KHUYEN NGHI",score=.9,cx=1106,cy=511),
                SimpleNamespace(norm="HUY",score=.8,cx=1064,cy=688),
                SimpleNamespace(norm="DUNG",score=.8,cx=1204,cy=688)]
        with patch("roklib.roster.talent_page",return_value=True), \
             patch("roklib.roster.read_text",return_value=labels):
            self.assertEqual(talent_use(sample("talent_ten")),("use_plan",1200,688))
            # With the preview's DÙNG visible, recovery chooses its verified HỦY.
            self.assertEqual(talent_recovery(sample("talent_ten")),("cancel_preview",1061,688))
