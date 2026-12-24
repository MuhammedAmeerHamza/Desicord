import tempfile
import unittest
from pathlib import Path

import dashboard_features as features


class GuildIsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_path = features.DB_PATH
        features.DB_PATH = Path(self.temp_dir.name) / "test.db"

    def tearDown(self):
        features.DB_PATH = self.original_path
        self.temp_dir.cleanup()

    def test_settings_are_isolated_by_guild(self):
        a = features.get_settings(1001)
        a["welcome"]["enabled"] = True
        a["welcome"]["message"] = "Welcome A"
        features.save_settings(1001, a, 11)

        b = features.get_settings(2002)
        self.assertFalse(b["welcome"]["enabled"])
        self.assertNotEqual(b["welcome"]["message"], "Welcome A")
        self.assertTrue(features.get_settings(1001)["welcome"]["enabled"])

    def test_moderation_cases_are_isolated_by_guild(self):
        features.add_case(1001, 10, 20, "warn", "test warning")
        features.add_case(2002, 30, 40, "timeout", "test timeout")
        cases_a = features.list_cases(1001)
        cases_b = features.list_cases(2002)
        self.assertEqual(len(cases_a), 1)
        self.assertEqual(cases_a[0]["action"], "warn")
        self.assertEqual(len(cases_b), 1)
        self.assertEqual(cases_b[0]["action"], "timeout")

    def test_event_banner_is_saved_per_guild_and_can_be_cleared(self):
        import io
        from PIL import Image

        image = Image.new("RGB", (320, 100), (20, 80, 40))
        output = io.BytesIO()
        image.save(output, format="PNG")
        features.save_event_banner(1001, output.getvalue())

        self.assertIsNotNone(features.get_event_banner(1001))
        self.assertIsNone(features.get_event_banner(2002))
        features.clear_event_banner(1001)
        self.assertIsNone(features.get_event_banner(1001))

    def test_case_limit_is_bounded(self):
        for n in range(60):
            features.add_case(1001, 10, 20, "warn", str(n))
        self.assertEqual(len(features.list_cases(1001, limit=500)), 50)


if __name__ == "__main__":
    unittest.main()
