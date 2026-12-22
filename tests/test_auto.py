import unittest
from unittest.mock import Mock,patch
from roklib.auto import run_auto,sample,return_city,mail,deselect_target
from roklib.vision import TemplateMatcher
from roklib.city import ROOT
from roklib.bot import BotStopped

class AutoTests(unittest.TestCase):
    def setUp(self):
        self.bot=Mock()
        self.bot.device.foreground.return_value='game/window'
        self.bot.stop_requested.return_value=False
        self.bot.device.screenshot.return_value=sample('city_idle')
        self.bot.matcher=TemplateMatcher(ROOT/'templates')

    def test_preview(self):
        self.assertEqual(run_auto(self.bot,'game'),"preview")
        self.bot.tap.assert_not_called()

    def test_order(self):
        order=[]
        with patch('roklib.auto.act',side_effect=lambda b,t,p,m: order.append(t) or 'idle'), \
             patch('roklib.auto.mail',side_effect=lambda *a: order.append('mail')), \
             patch('roklib.auto.run_city',side_effect=lambda b,t,p,m: order.append(t) or 'tap unverified'), \
             patch('roklib.auto.campaign',return_value='completed') as fight:
            self.assertEqual(run_auto(self.bot,'game',True),'completed')
            self.assertEqual(order,['harvest','mail','hero','infantry','grow','build-mill'])
            fight.assert_called_once_with(self.bot,'game',3,True)

    def test_mail(self):
        self.bot.device.screenshot.side_effect=[sample(n) for n in ('city_idle','s11_mail','s12_mail_after_claim') for _ in range(2)]
        self.assertEqual(mail(self.bot,'game'),'mail checked')
        self.assertEqual(self.bot.tap.call_count,3)

    def test_return(self):
        self.bot.device.screenshot.side_effect=[sample(n) for n in ('hero_exp','hero_panel') for _ in range(3)]+[sample('city_idle')]
        self.assertTrue(return_city(self.bot,'game'))
        self.assertEqual(self.bot.tap.call_count,2)

    def test_dismiss_building(self):
        self.bot.device.screenshot.side_effect=[sample("barracks_selected")]*3+[sample("city_idle")]
        self.assertTrue(return_city(self.bot,"game"))
        self.bot.tap.assert_called_once()
        self.assertEqual(self.bot.tap.call_args.args[-1],"deselect_barracks")

    def test_dismiss_selected_building_with_shaded_city_grass(self):
        img=sample("barracks_selected").copy()
        # Reproduce the darker/wider city grass range in the hall10 failure.
        # The old narrow HSV mask found no safe clearing on that screen.
        import cv2
        hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
        old=cv2.inRange(hsv,(32,115,135),(43,190,205))
        hsv[old>0]=(45,100,100)
        shaded=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
        self.assertIsNotNone(deselect_target(shaded))
        self.bot.device.screenshot.side_effect=[shaded]*3+[sample("city_idle")]
        self.assertTrue(return_city(self.bot,"game"))
        self.bot.tap.assert_called_once()

    def test_preview_selected(self):
        self.bot.device.screenshot.return_value=sample("barracks_selected")
        self.assertEqual(run_auto(self.bot,"game"),"preview")
        self.bot.tap.assert_not_called()

    def test_offset_placement(self):
        from roklib.construction import decide
        img=sample("build_offset")
        self.assertEqual(decide(img,"mill",selected_target="mill"),("build_confirm",719,146))
        self.assertIsNone(decide(img,"mill"))
        self.bot.device.screenshot.side_effect=[img]*3+[sample("city_idle")]
        self.assertTrue(return_city(self.bot,"game"))
        self.bot.tap.assert_called_once_with(570,146,1.6,"cancel_placement")

    def test_missing_mill_label(self):
        from roklib.city import read_text,panel
        img=sample("mill_live")
        items=[i for i in read_text(img) if i.norm!="NANG CAP"]
        with patch("roklib.city.read_text",return_value=items):
            self.assertEqual(panel(img,"mill")[0],"ready")
            blocked=img.copy()
            blocked[510:551,900:1075]=0
            self.assertEqual(panel(blocked,"mill")[0],"stop")

    def test_block(self):
        self.bot.device.screenshot.return_value=sample('s12_mail_after_claim')
        self.assertFalse(return_city(self.bot,'game'))
        self.bot.tap.assert_not_called()
        self.bot.stop_requested.return_value=True
        with self.assertRaises(BotStopped):
            run_auto(self.bot,'game',True)
