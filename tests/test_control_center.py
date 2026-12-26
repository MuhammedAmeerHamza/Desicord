import tempfile
import unittest
from pathlib import Path

import control_center


class ControlCenterTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db = control_center.DB_PATH
        control_center.DB_PATH = Path(self.temp_dir.name) / "control-center.db"

    def tearDown(self):
        control_center.DB_PATH = self.original_db
        self.temp_dir.cleanup()

    def test_default_profile_is_general_community(self):
        self.assertEqual(control_center.get_profile(123), "community")

    def test_profile_is_saved_per_guild(self):
        control_center.set_profile(123, "gaming")
        control_center.set_profile(456, "education")
        self.assertEqual(control_center.get_profile(123), "gaming")
        self.assertEqual(control_center.get_profile(456), "education")

    def test_unknown_profile_is_rejected(self):
        with self.assertRaises(ValueError):
            control_center.set_profile(123, "unknown")

    def test_roadmap_progress_is_derived_from_milestones(self):
        completed, total, percentage = control_center.roadmap_progress()
        self.assertEqual(completed, 6)
        self.assertEqual(total, 9)
        self.assertEqual(percentage, 67)


if __name__ == "__main__":
    unittest.main()
