import unittest
from unittest.mock import patch,Mock
from types import SimpleNamespace
from roklib import layout_pilot as layout,speedups as s

class Trial(unittest.TestCase):
    def test_grid(self):
        with patch.object(layout,'locate',return_value=dict(quarry=(600,400),farm=(710,340),mill=(800,310))),patch.object(layout,'clear',side_effect=[False,True]):
            self.assertEqual(layout.plan(None),[('mill',(800,310),(490,460))])

    def test_rewind(self):
        bot=Mock()
        bot.stop_requested.return_value=False
        im=s.sample('city6')
        top=im.copy()
        top[205:624,220:840]=0
        small,big=s.Boost(True,1),s.Boost(False,60)
        with (patch.object(s,'frame',side_effect=[im,top,top]),
              patch.object(s,'close',return_value=True),
              patch.object(s,'read_text',return_value=[]),
              patch.object(s,'_clock',return_value=3620),
              patch.object(s,'_rows',side_effect=[{small:300},{big:310},{big:310}]),
              patch.object(s,'_scroll',return_value=True) as scroll,
              patch.object(s,'_apply',return_value=False) as apply):
            s._spend(bot,'game')
            self.assertEqual(scroll.call_args.args[-1],False)
            self.assertEqual(apply.call_args.args[3],big)
