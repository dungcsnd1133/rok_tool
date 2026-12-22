import unittest
from unittest.mock import Mock,patch,call
from roklib import recovery as r, hall_goal as h
from roklib.adb import ADBError
from roklib.auto import sample
from roklib import tavern

class Continuous(unittest.TestCase):
    def setUp(self):
        self.bot=Mock()
        self.bot.device.serial='emulator-5554'
        self.bot.stop_requested.return_value=False

    def test_retry(self):
        with patch.object(r,'_session',side_effect=['check screen',ADBError('offline'),'screen changed','check quests','completed']):
            self.assertEqual(r.supervise(self.bot,'game',True),'completed')
        self.assertEqual(self.bot.sleep.call_args_list,[call(15),call(30),call(45),call(45)])

    def test_tutorial_partial_frame(self):
        from roklib.roster import skill_exit
        im=sample("skillintro6").copy()
        im[630:,:660]=0
        self.assertEqual(skill_exit(im),("skill_tutorial",1065,655))
        import numpy as np
        im[625:688,1020:1096]=np.roll(im[625:688,1020:1096],-12,axis=1)
        self.assertEqual(skill_exit(im),("skill_tutorial",1065,655))
        im[625:688,1020:1096]=0
        self.assertIsNone(skill_exit(im))

    def test_interrupted_book(self):
        from roklib.roster import close_book
        with patch.object(r,"frame",return_value=sample("xp8")), patch.object(r,"checked_tap",return_value=True) as tap:
            self.assertTrue(r.recover(self.bot,"game"))
            tap.assert_called_once_with(self.bot,"game",close_book)

    def test_other_device(self):
        self.bot.device.serial="127.0.0.1:16555"
        with patch.object(r,"_session",side_effect=["dependency loop","completed"]):
            self.assertEqual(r.supervise(self.bot,"game",True),"completed")
        self.bot.sleep.assert_called_once_with(15)

    def test_stop(self):
        self.bot.stop_requested.side_effect=[False,True]
        with patch.object(r,'_session',return_value='check city') as run:
            self.assertEqual(r.supervise(self.bot,'game',True),'stopped')
            run.assert_called_once()

    def test_unknown_upgrade_never_repeats(self):
        with patch.object(r,'_session',return_value='upgrade unverified'):
            self.assertEqual(r.supervise(self.bot,'game',True),'upgrade unverified')
        self.bot.sleep.assert_not_called()

    def test_room(self):
        self.assertEqual(tavern.leave(sample('silver_key')),('leave_tavern',38,38))
        self.assertIsNone(h.clear_selection(sample('silver_key')))

    def test_radial(self):
        import numpy as np
        im=np.full((720,1280,3),(50,135,112),np.uint8)
        with patch('roklib.hammer.hammer',return_value=True),patch.object(h,'green',return_value=('arrow',640,510)):
            _,x,y=h.clear_selection(im)
            self.assertTrue(abs(x-640)>260 or abs(y-510)>135)
