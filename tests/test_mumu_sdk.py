import unittest
from unittest.mock import Mock, patch
from roklib.mumu_sdk import Reader, index_for
from roklib.adb import Device, _complete_frame
import numpy as np

class SDK(unittest.TestCase):
    def test_rejects_partial_adb_frame_with_zero_filled_edge_block(self):
        frame=np.full((720,1280,3),80,np.uint8)
        frame[630:720,:660]=0
        self.assertFalse(_complete_frame(frame))

        # Small legitimate black UI details and non-edge regions remain valid.
        frame[:]=80
        frame[100:160,100:160]=0
        self.assertTrue(_complete_frame(frame))

    def test_ports(self):
        rows=[dict(index=str(i),adb_port=16384+i*32,is_android_started=True) for i in range(3)]
        self.assertEqual(index_for("127.0.0.1:16416",rows),1)
        self.assertEqual(index_for("emulator-5554",rows),0)
        self.assertEqual(index_for("127.0.0.1:16448",rows),2)
        with self.assertRaises(ValueError):index_for("unknown",rows)
        with self.assertRaises(ValueError):index_for("127.0.0.1:16416",rows*2)

    def test_timeout(self):
        d=Device("test",adb_path="adb")
        r=d.sdk_reader=Reader(d.serial,Mock())
        r.proc=Mock()
        r.pipe=Mock()
        r.pipe.poll.return_value=False
        r.verify=r.changed=float("inf")
        d._adb_screenshot=Mock(return_value="fallback")
        for _ in range(2):self.assertEqual(d.screenshot(),"fallback")
        self.assertIsNone(r.proc)
        r.pipe.send.assert_called_once()
        self.assertEqual(d._adb_screenshot.call_count,2)

    def test_wrong_device(self):
        r=Reader("test",Mock())
        r.proc=r.pipe=Mock()
        r.shared=np.tile(np.arange(256,dtype=np.uint8),10800)
        r.verify=0
        adb=Mock(return_value=np.zeros((720,1280,3),np.uint8))
        with patch.object(r,"receive",return_value=True):
            self.assertIs(r.read(adb),adb.return_value)
        self.assertIsNone(r.proc)

    def test_changed_sdk_frame_is_revalidated_before_verify_deadline(self):
        r=Reader("test",Mock())
        r.proc=r.pipe=Mock()
        r.shared=np.tile(np.arange(256,dtype=np.uint8),10800)
        r.verify=r.changed=float("inf")
        r.previous=np.zeros((54,96,3),np.uint8)
        adb=Mock(return_value=np.zeros((720,1280,3),np.uint8))
        with patch.object(r,"receive",return_value=True):
            self.assertIs(r.read(adb),adb.return_value)
        self.assertEqual(adb.call_count,2)  # validation, then safe fallback
        self.assertIsNone(r.proc)

    def test_autoplay(self):
        from roklib.campaign import active_battle
        from roklib.auto import sample
        self.assertTrue(active_battle(sample("battle18")))
        self.assertFalse(active_battle(sample("city6")))
        self.assertFalse(active_battle(sample("now")))

    def test_stage_story(self):
        from roklib.campaign import advisor_story
        from roklib.auto import sample
        self.assertEqual(advisor_story(sample("advisor_stage40"))[0],"advisor_story_next")
        self.assertIsNone(advisor_story(sample("battle18")))
