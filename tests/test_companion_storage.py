from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import companion_storage as storage


class CompanionStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.original_path = storage.DB_PATH
        storage.DB_PATH = Path(self.temp_dir.name) / "desicord-test.db"
        self.addCleanup(setattr, storage, "DB_PATH", self.original_path)

    def test_legacy_settings_migrate_without_losing_values(self) -> None:
        with sqlite3.connect(storage.DB_PATH) as db:
            db.execute("""CREATE TABLE companion_settings (
                guild_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0,
                paused INTEGER NOT NULL DEFAULT 0, channel_ids TEXT NOT NULL DEFAULT '[]',
                interval_minutes INTEGER NOT NULL DEFAULT 60,
                last_question_at REAL NOT NULL DEFAULT 0
            )""")
            db.execute("""CREATE TABLE companion_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id TEXT NOT NULL,
                action TEXT NOT NULL, created_at REAL NOT NULL
            )""")
            db.execute(
                "INSERT INTO companion_settings VALUES (?, ?, ?, ?, ?, ?)",
                ("12345", 1, 0, json.dumps([111, 222]), 60, 1234.5),
            )

        settings = storage.get_settings(12345)
        self.assertTrue(settings["enabled"])
        self.assertFalse(settings["paused"])
        self.assertEqual(settings["channel_ids"], [111, 222])
        self.assertEqual(settings["interval_minutes"], 60)
        self.assertEqual(settings["last_question_at"], 1234.5)
        self.assertEqual(settings["personality"], "friendly")
        self.assertIn("Roman Urdu", settings["language_priority"])

    def test_update_settings_round_trip(self) -> None:
        saved = storage.update_settings(
            77,
            enabled=True,
            paused=True,
            channel_ids=[300, 100, 300],
            interval_minutes=12,
            personality="rage",
            language_priority=["English", "Roman Urdu"],
        )
        loaded = storage.get_settings(77)
        self.assertEqual(saved["channel_ids"], [100, 300])
        self.assertEqual(loaded["channel_ids"], [100, 300])
        self.assertTrue(loaded["enabled"])
        self.assertTrue(loaded["paused"])
        self.assertEqual(loaded["interval_minutes"], 12)
        self.assertEqual(loaded["personality"], "rage")
        self.assertEqual(loaded["language_priority"], ["English", "Roman Urdu"])

    def test_interval_is_clamped(self) -> None:
        self.assertEqual(storage.update_settings(1, interval_minutes=1)["interval_minutes"], 12)
        self.assertEqual(storage.update_settings(1, interval_minutes=9999)["interval_minutes"], 360)

    def test_usage_limit_counts_only_allowed_consumptions(self) -> None:
        self.assertTrue(storage.consume_limit(9, "ambient", 2, 60))
        self.assertTrue(storage.consume_limit(9, "ambient", 2, 60))
        self.assertFalse(storage.consume_limit(9, "ambient", 2, 60))
        self.assertTrue(storage.consume_limit(9, "direct", 1, 60))


if __name__ == "__main__":
    unittest.main()
