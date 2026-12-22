import unittest
import time
from types import SimpleNamespace
from unittest.mock import Mock, patch
from roklib import speedups as s
from roklib.speedups import choose,arrow,timer,sample,read_text
from dataclasses import replace

class SpeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.im = sample("speedlist")
        cls.labels = read_text(cls.im)

    def test_speed(self):
        im=self.im
        text=self.labels
        self.assertEqual(choose(im,text)[0],'building_5')
        short=[replace(i,norm='00 00 58') if i.cy==148 or 130<i.cy<166 else i for i in text]
        self.assertIsNone(choose(im,short))
        blocked=im.copy()
        blocked[208:588,850:1060]=0
        self.assertIsNone(choose(blocked,text))
        self.assertIsNone(choose(sample('dailyshop6'),text))
        self.assertTrue(timer(sample('troops6')))
        self.assertTrue(arrow(sample('speedmine')))

    def test_hours_and_minutes(self):
        for label, minutes in (("60 PHUT",60), ("1 GIO",60), ("3 GIO",180),
                               ("8GIO",480), ("30 PHUT",30)):
            with self.subTest(label=label):
                labels = [replace(i, norm="09 00 00") if 130<i.cy<166 else
                          replace(i, norm=i.norm.replace("5 PHUT",label))
                          if i.cx>320 and 210<i.cy<270 else i for i in self.labels]
                self.assertEqual(choose(self.im, labels)[0], f"building_{minutes}")

    def test_mix(self):
        options = [s.Boost(False,1),s.Boost(False,60),s.Boost(True,60),
                   s.Boost(True,30),s.Boost(True,15),s.Boost(True,5)]
        left = 2*3600 + 36*60 + 45
        result = []
        while (best := s._best(options,left)):
            result.append(best)
            options.remove(best)
            left -= best.minutes*60 + 4
        self.assertEqual([b.minutes for b in result],[60,60,30,5,1])
        self.assertFalse(result[0].universal)
        self.assertEqual(left,25)
        self.assertIsNone(s._best([s.Boost(True,60)],3600+11))

    def test_reject_ambiguous_missing_stock_or_purchase(self):
        row = [i for i in self.labels if i.cy<310]
        clock = next(i for i in row if 130<i.cy<166)
        self.assertIsNone(choose(self.im,row+[clock]))
        self.assertIsNone(choose(self.im,[i for i in row if i.cy<274]))
        self.assertIsNone(choose(self.im,row+[replace(clock,norm="MUA SU DUNG",cx=955,cy=253)]))
        self.assertIsNone(choose(self.im,[replace(i,norm="TANG TOC 1 GIO")
            if i.norm.startswith("TANG TOC XAY") else replace(i,norm="03 00 00")
            if i is clock else i for i in row]))

    def test_fresh_timer_and_moving_row(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        boost = s.Boost(False,5)
        with patch.object(s,"frame",return_value=self.im), patch.object(s,"_clock_crop",return_value=295):
            self.assertFalse(s._apply(bot,"game",self.im,boost,254,646,time.monotonic()))
        changed = self.im.copy()
        changed[220:275,860:1050] = 0
        bot.device.screenshot.side_effect = [self.im,changed]
        with patch.object(s,"frame",return_value=self.im), patch.object(s,"_clock_crop",return_value=642):
            self.assertFalse(s._apply(bot,"game",self.im,boost,254,646,time.monotonic()))
        bot.tap.assert_not_called()

    def test_scroll_relocate_and_stop_on_unverified_use(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        hour,minute = s.Boost(False,60),s.Boost(True,1)
        shop = SimpleNamespace(norm="MUA CAC GOI",cy=500)
        second = self.im.copy()
        second[205:624,220:840]=0
        with (patch.object(s,"frame",side_effect=[self.im,second,self.im,self.im]),
              patch.object(s,"read_text",side_effect=[[],[shop],[],[]]),
              patch.object(s,"_clock",side_effect=[5000,4998,4995,4990]),
              patch.object(s,"_rows",side_effect=[{hour:254},{minute:260},{hour:381}]),
              patch.object(s,"_scroll",return_value=True) as scroll,
              patch.object(s,"_apply",return_value=True) as apply):
            s._spend(bot,"game")
            self.assertEqual([c.args[2] for c in scroll.call_args_list],[True,False])
            self.assertEqual(apply.call_count,1)
            self.assertEqual(apply.call_args.args[3:5],(hour,381))

    def test_larger_universal_on_next_page(self):
        bot = Mock()
        bot.stop_requested.return_value = False
        small, minute, hour = s.Boost(False,5), s.Boost(True,1), s.Boost(True,60)
        marker = SimpleNamespace(norm="TANGTOC1PHUT",cx=430,cy=400)
        shop = SimpleNamespace(norm="MUA",cy=500)
        with (patch.object(s,"frame",return_value=self.im),
              patch.object(s,"read_text",side_effect=[[marker],[shop]]),
              patch.object(s,"_clock",side_effect=[4000,3998]),
              patch.object(s,"_rows",side_effect=[{small:250,minute:400},{hour:380}]),
              patch.object(s,"_scroll",return_value=True) as scroll,
              patch.object(s,"_apply",return_value=False) as apply):
            s._spend(bot,"game")
            scroll.assert_called_once_with(bot,"game",True)
            self.assertEqual(apply.call_args.args[3:5],(hour,380))

    def test_disabled(self):
        bot = Mock(dry_run=False,use_speedups=False)
        self.assertFalse(s.use(bot,"game"))
        bot.device.screenshot.assert_not_called()

    def test_ambiguous_number_needs_independent_confirmation(self):
        stock = SimpleNamespace(norm="DA SO HUU LL",cx=387,cy=286,score=.83)
        weak = SimpleNamespace(norm="11",score=.53)
        clear = SimpleNamespace(norm="11",score=.66)
        with patch.object(s,"read_text",side_effect=[[weak],[clear]]):
            self.assertTrue(s._owned(self.im,[stock],254))
        with patch.object(s,"read_text",return_value=[weak]):
            self.assertFalse(s._owned(self.im,[stock],254))

    def test_wait_for_scroll_to_settle(self):
        bot = Mock(dry_run=False)
        bot.stop_requested.return_value = False
        bot.device.foreground.return_value = "game/activity"
        moving = self.im.copy()
        moving[210:620] = self.im[218:628]
        with patch.object(s,"frame",side_effect=[self.im,moving,self.im,self.im]):
            self.assertTrue(s._scroll(bot,"game",True))
        bot.device.swipe.assert_called_once_with(604,450,604,290,700)
        bot.tap.assert_not_called()

    def test_quantity_hint_rechecks_multiplier_not_pulsing_body(self):
        bot=Mock(dry_run=False,use_speedups=True)
        boost=s.Boost(True,1)
        now=time.monotonic()
        for count in (1,2):
            with self.subTest(count=count), \
                 patch.object(s,"_suggestion",return_value=count), \
                 patch.object(s,"frame",return_value=self.im), \
                 patch.object(s,"close",return_value=("close_speedups",1091,82)), \
                 patch.object(s,"_use_button",return_value=True), \
                 patch.object(s,"_clock_crop",return_value=180), \
                 patch.object(s,"checked_tap",side_effect=lambda bot,p,fn: bool(fn(self.im))) as tap:
                self.assertEqual(s._apply_hint(bot,"game",self.im,boost,385,180,now),count)
                tap.assert_called_once()

    def test_x1_hint_can_use_position_bound_full_frame_ocr(self):
        hint=SimpleNamespace(norm="X1",score=.65,cx=777,cy=384)
        self.assertEqual(s._hint_ocr([hint],385),1)
        wrong=SimpleNamespace(norm="X1",score=.9,cx=600,cy=384)
        self.assertIsNone(s._hint_ocr([wrong],385))
