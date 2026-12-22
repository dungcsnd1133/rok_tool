import unittest
import cv2
from unittest.mock import Mock, patch
from roklib import recovery as r
from roklib.auto import sample, LostFocus, frame
from roklib.hall_goal import teleport_warning
from roklib.bot import BotStopped

class Resume(unittest.TestCase):
    def setUp(self):
        self.bot=Mock()
        self.bot.device.serial='emulator-5554'
        self.bot.stop_requested.return_value=False
        self.pkg='com.lilithgame.roc.gp'

    def test_launcher(self):
        home='mCurrentFocus=Window{989a295 u0 app.lawnchair/app.lawnchair.LawnchairLauncher}'
        self.bot.device.foreground.side_effect=[home,home,self.pkg+'/activity']
        with patch('roklib.hall_goal.run_goal',return_value='completed'),patch.object(r,'recover'):
            self.assertEqual(r.supervise(self.bot,self.pkg,True),'completed')
        self.bot.device.shell.assert_called_once_with('monkey','-p',self.pkg,'-c','android.intent.category.LAUNCHER','1')

    def test_vn_launcher(self):
        self.bot.device.serial="127.0.0.1:16416"
        self.pkg="com.rok.gp.vn"
        self.test_launcher()

    def test_no_hijack(self):
        self.assertFalse(r.launcher('other.app/app.lawnchair'))
        self.bot.device.foreground.return_value='other.app/activity'
        with self.assertRaises(LostFocus):
            frame(self.bot,self.pkg)
        self.bot.device.shell.assert_not_called()

    def test_stop(self):
        self.bot.stop_requested.return_value=True
        with self.assertRaises(BotStopped) as ex:
            frame(self.bot,self.pkg)
        self.assertNotIsInstance(ex.exception,LostFocus)

    def test_disconnect(self):
        with patch.object(r,'_session',side_effect=[LostFocus(), 'completed']):
            self.assertEqual(r.supervise(self.bot,self.pkg,True),'completed')
        self.bot.sleep.assert_called_once_with(15)

    def test_warning(self):
        self.assertTrue(teleport_warning(sample('teleport8')))
        self.assertFalse(teleport_warning(sample('notice_recent')))
        self.assertIsNone(r.start_screen(sample('teleport8')))
        self.assertTrue(r.start_screen(sample('home_start1')))

    def test_start_screen_allows_animated_prompt_background(self):
        im=sample('home_start1').copy()
        # Simulate a different animation frame behind the translucent prompt.
        roi=im[578:629,530:750]
        transform=cv2.getRotationMatrix2D((110,25),0,1)
        transform[0,2]=12
        shifted=cv2.warpAffine(roi,transform,(220,51),
                               borderMode=cv2.BORDER_REFLECT)
        cv2.addWeighted(roi,.55,shifted,.45,0,roi)
        self.assertEqual(r.start_screen(im),("start_game",640,602))

        # The prompt alone is insufficient: never tap without the static logo.
        im[32:110,70:221]=0
        self.assertIsNone(r.start_screen(im))

    def test_start_screen_retries_after_reader_transition_frame(self):
        start=sample('home_start1')
        self.bot.device.foreground.return_value=self.pkg+'/activity'
        # The first frame identifies the prompt.  A transient SDK/ADB switch
        # then fails the first safe check; the retry gets two stable frames.
        with patch.object(r,'frame',return_value=start), \
             patch.object(r,'checked_tap',side_effect=[False,True]) as safe_tap:
            self.assertTrue(r.recover(self.bot,self.pkg,resume=True))
        self.assertEqual(safe_tap.call_count,2)
        self.assertTrue(all(call.args==(self.bot,self.pkg,r.start_screen)
                            for call in safe_tap.call_args_list))
        self.assertEqual(self.bot.sleep.call_args_list,
                         [unittest.mock.call(.5),unittest.mock.call(8)])
