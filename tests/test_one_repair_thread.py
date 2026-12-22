import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from roklib import repair_event as r


class DirectInbox(unittest.TestCase):
    """The error inbox is plain files for the assistant; it never runs Codex."""

    def bot(self):
        bot = Mock(repair_enabled=True, dry_run=False)
        bot.device.serial = "emulator-5554"
        bot.stop_requested.return_value = False
        return bot

    def test_submit_writes_files_without_subprocess(self):
        import numpy as np
        image = np.zeros((720, 1280, 3), dtype=np.uint8)
        bot = self.bot()
        with tempfile.TemporaryDirectory() as d, patch.object(r, "OUT", Path(d)), \
             patch.object(r, "BASE", Path(d)), patch.object(subprocess, "Popen") as spawn:
            name = r.submit(bot, "check screen", image=image)
            self.assertTrue(name)
            spawn.assert_not_called()
            folder = Path(d) / name
            data = json.loads((folder / "report.json").read_text("utf8"))
            self.assertEqual(data["serial"], "emulator-5554")
            self.assertTrue(data["reason"].startswith("check screen"))
            self.assertEqual((folder / "state.txt").read_text("utf8"), "moi")
            self.assertTrue((folder / "screen.png").is_file())
            # The chat/bottom strip is blanked before saving evidence.
            import cv2
            saved = cv2.imread(str(folder / "screen.png"))
            self.assertEqual(int(saved[680, 300].sum()), 0)
            # The same failure within the dedup window is not recorded twice.
            self.assertIsNone(r.submit(bot, "check screen", image=image))
            self.assertEqual(len(r.errors()), 1)

    def test_resolve_and_states(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r, "OUT", Path(d)):
            name = r.submit(self.bot(), "check city")
            self.assertEqual(len(r.pending()), 1)
            row = r.resolve(name, "đã sửa mã", "da_sua")
            self.assertEqual(row["status"], "da_sua")
            self.assertEqual(r.pending(), {})
            self.assertEqual(r.errors(), [])
            self.assertEqual(len(r.errors(include_resolved=True)), 1)
            # Unknown or traversal names are rejected.
            self.assertIsNone(r.resolve("../etc", "", "da_sua"))
            self.assertIsNone(r.image_path(".."))
            self.assertIsNone(r.resolve(name, "", "bogus"))

    def test_no_codex_entry_points_remain(self):
        self.assertFalse(hasattr(r, "command"))
        self.assertFalse(hasattr(r, "repair"))
        self.assertFalse(hasattr(r, "drain"))
        source = Path(r.__file__).read_text("utf8")
        self.assertNotIn("subprocess", source)
        self.assertNotIn("codex", source.lower())
