import tempfile
import unittest
from pathlib import Path

import rules_manager


class RulesManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_path = rules_manager.DB_PATH
        rules_manager.DB_PATH = Path(self.temp_dir.name) / "rules.db"

    def tearDown(self):
        rules_manager.DB_PATH = self.original_path
        self.temp_dir.cleanup()

    def test_templates_have_three_distinct_presets(self):
        self.assertEqual(set(rules_manager.RULE_TEMPLATES), {"friendly", "gaming", "strict"})
        self.assertEqual(len({tuple(v["rules"]) for v in rules_manager.RULE_TEMPLATES.values()}), 3)

    def test_rules_are_saved_per_guild(self):
        payload = {
            "template_key": "gaming", "title": "Our Gaming Rules",
            "rules": ["Respect other players.", "No cheating."],
            "channel_id": "123456789", "replace_existing": True,
        }
        rules_manager.save_rules_config(1001, payload, 77)
        other = rules_manager.get_rules_config(2002)
        self.assertEqual(other["template_key"], "friendly")
        saved = rules_manager.get_rules_config(1001)
        self.assertEqual(saved["title"], "Our Gaming Rules")
        self.assertEqual(saved["rules"], payload["rules"])
        self.assertEqual(saved["channel_id"], "123456789")

    def test_invalid_rules_are_rejected(self):
        with self.assertRaises(ValueError):
            rules_manager.normalize_rules_payload({
                "template_key": "unknown", "title": "Rules", "rules": ["One"], "channel_id": ""
            })
        with self.assertRaises(ValueError):
            rules_manager.normalize_rules_payload({
                "template_key": "friendly", "title": "Rules", "rules": [], "channel_id": ""
            })

    def test_banner_upload_is_normalized(self):
        from PIL import Image
        import io
        image = Image.new("RGB", (320, 100), (20, 80, 40))
        output = io.BytesIO()
        image.save(output, format="JPEG")
        result = rules_manager.normalize_banner(output.getvalue())
        with Image.open(io.BytesIO(result)) as normalized:
            self.assertEqual(normalized.size, rules_manager.BANNER_SIZE)
            self.assertEqual(normalized.format, "PNG")
        rules_manager.save_banner(1001, output.getvalue())
        self.assertEqual(rules_manager.get_banner(1001), result)
        self.assertIsNone(rules_manager.get_banner(2002))


if __name__ == "__main__":
    unittest.main()
