import unittest
import numpy as np
from unittest.mock import patch
from types import SimpleNamespace
from roklib import queues as q

class QueueTests(unittest.TestCase):
    def test_variable_training_batch(self):
        im=q.sample("horse_train6")
        def label(x,y,value):
            return SimpleNamespace(cx=x,cy=y,norm=value,score=.9)
        labels=[label(1025,422,"150"),label(984,577,"HUAN LUYEN"),
                label(982,604,"00 37 30"),label(773,482,"9 0K"),label(946,482,"6 0K")]
        self.assertEqual(q.batch_cost(im,labels),9000)
        self.assertIsNone(q.batch_cost(im,labels[:-1]))
        labels[2].norm="00 50 00"
        self.assertIsNone(q.batch_cost(im,labels))
        labels[2].norm="00 37 30"
        labels[0].norm="300"
        labels[2].norm="01 02 30"
        labels[3].norm=labels[4].norm="15 0K"
        self.assertEqual(q.batch_cost(im,labels),15000)
        labels[1].norm="NGAY"
        self.assertIsNone(q.batch_cost(im,labels))

    def test_archer_batch_uses_twelve_and_half_seconds(self):
        im=q.sample("archer_train6")
        def label(x,y,value):
            return SimpleNamespace(cx=x,cy=y,norm=value,score=.9)
        labels=[label(1025,422,"50"),label(984,577,"HUAN LUYEN"),
                label(982,604,"00 10 25"),label(773,482,"2 0K"),
                label(946,482,"3 0K")]
        self.assertEqual(q.batch_cost(im,labels),3000)

    def test_mumu_idle_template_taps_building_center(self):
        image=np.zeros((720,1280,3),dtype=np.uint8)
        tpl=q.sample("m2_idle_range")
        image[200:318,500:624]=tpl
        with patch.object(q,"city_visible",return_value=True):
            self.assertEqual(q.idle(image,"range"),("range",562,259))

    def test_range_marker_wins_over_same_location_stable_false_positive(self):
        image=np.zeros((720,1280,3),dtype=np.uint8)
        with patch.object(q,"city_visible",return_value=True), \
             patch("roklib.queues.cv2.minMaxLoc",
                   side_effect=[(0,.91,(0,0),(600,250)),
                                (0,.91,(0,0),(600,250))]):
            self.assertIsNone(q.idle(image,"stable"))

    def test_idle_marker_may_move_slightly_between_verified_frames(self):
        image=np.zeros((720,1280,3),dtype=np.uint8)
        target=("range",649,313)
        with patch.object(q,"idle",return_value=("range",672,291)):
            self.assertEqual(q.same_idle(image,"range",target),target)
        with patch.object(q,"idle",return_value=("range",700,291)):
            self.assertIsNone(q.same_idle(image,"range",target))

    def test_irrigation_progress(self):
        tree=q.sample("research6").copy()
        self.assertIsNotNone(q.irrigation(tree))
        tree[335:340,580:598]=(149,99,0)
        self.assertIsNone(q.irrigation(tree))
        panel=q.sample("irrigation6").copy()
        panel[505:561,904:1061]=0
        self.assertIsNone(q.research(panel))
        self.assertIsNotNone(q.close_irrigation(panel))
        self.assertIsNone(q.close_irrigation(tree))

    def test_cost(self):
        for name in ("infantry50","horse_train6","archer_train6"):
            im=q.sample(name).copy()
            self.assertEqual(q.train(im)[0],name)
            im[467:496,750:800]=0
            self.assertIsNone(q.train(im))

    def test_reserve(self):
        stock=[SimpleNamespace(cx=x,cy=20,norm="55 600",score=.98) for x in (847,970)]
        self.assertTrue(q.enough(stock,1200))
        self.assertFalse(q.enough(stock,2500))
        self.assertFalse(q.enough(stock[:1],1200))

    def test_collect(self):
        im=q.sample("troop_ready").copy()
        self.assertEqual(q.ready(im)[0],"collect_range")
        im[235:303,620:680]=0
        self.assertEqual(q.ready(im)[0],"collect_stable")
        self.assertIsNone(q.ready(q.sample("infantry50")))

    def test_semantic_siege_panel(self):
        image=np.zeros((720,1280,3),dtype=np.uint8)
        labels=[SimpleNamespace(norm="HUAN LUYEN QUAN BAO VAY",score=.9,cx=640,cy=83),
                SimpleNamespace(norm="XE DUC THANH",score=.9,cx=670,cy=283),
                SimpleNamespace(norm="HUAN LUYEN",score=.9,cx=984,cy=578),
                SimpleNamespace(norm="1 2K",score=.9,cx=773,cy=482),
                SimpleNamespace(norm="1 2K",score=.9,cx=947,cy=482)]
        with patch.object(q,"read_text",return_value=labels):
            self.assertEqual(q.panel_close(image),("leave_training",1098,82))
            self.assertEqual(q.train(image),("notice_trainSiege1",983,578))

    def test_selected_range_menu_ignores_persistent_idle_marker(self):
        image=np.zeros((720,1280,3),dtype=np.uint8)
        image[570:670,690:810]=(200,150,50)
        labels=[SimpleNamespace(norm="TRUONG BAN",score=.9,cx=620,cy=343),
                SimpleNamespace(norm="CAP DO 2",score=.9,cx=620,cy=377)]
        with patch.object(q,"city_visible",return_value=True), \
             patch.object(q,"read_text",return_value=labels):
            self.assertEqual(q.menu(image),("train_menu",752,617))
