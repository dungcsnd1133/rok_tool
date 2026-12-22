import unittest
from unittest.mock import Mock,patch
from roklib import auto,tavern

class DynamicUI(unittest.TestCase):
    def test_moved(self):
        i=auto.sample("epic_reveal").copy()
        btn=i[505:576,825:1076].copy()
        i[505:576,825:1076]=0
        self.assertIsNone(tavern.new_hero(i))
        i[551:622,872:1123]=btn
        self.assertEqual(tavern.new_hero(i),("new_epic",996,585))
        i[:120]=0
        self.assertIsNone(tavern.new_hero(i))

    def test_frames(self):
        b=Mock(fast_ui=True)
        b.stop_requested.return_value=False
        b.device.foreground.return_value="game/app"
        with patch.object(auto,"frame",side_effect=[1,2]) as f:
            self.assertTrue(auto.checked_tap(b,"game",lambda i:("claim",12,34) if i==1 else None,initial=1,ready=lambda i:i==2))
            self.assertEqual(f.call_count,2)
            b.tap.assert_called_once()
        b.tap.reset_mock()
        with patch.object(auto,"frame",return_value=2):
            self.assertFalse(auto.checked_tap(b,"game",lambda i:("claim",i,34),initial=1))
            b.tap.assert_not_called()
