import os,unittest
from unittest.mock import patch
from roklib.features import KEYS,current,validate

class Choices(unittest.TestCase):
    def test_default(self):
        self.assertEqual(validate(None),list(KEYS))
    def test_validation(self):
        for bad in [[],["quests","quests"],["other"],[""],[1],"care",{}]:
            with self.assertRaises(ValueError):
                validate(bad)
    def test_workers(self):
        for key in KEYS:
            with patch.dict(os.environ,ROKBOT_FEATURES=key):
                self.assertEqual(current(),{key})
    def test_order(self):
        self.assertEqual(validate(["build","quests"]),["quests","build"])
