import tempfile
import unittest
from pathlib import Path

import meme_center


class MemeCenterTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = meme_center.DB_PATH
        meme_center.DB_PATH = Path(self.temp_dir.name) / "memes.sqlite3"

    def tearDown(self):
        meme_center.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_defaults_are_global_english_sources(self):
        prefs = meme_center.load_preferences(123)
        self.assertEqual(prefs["languages"], ["English"])
        self.assertIn("General Internet", prefs["categories"])
        self.assertIn("USA", prefs["regions"])

    def test_preferences_round_trip(self):
        prefs = {
            "categories": ["General Internet"],
            "regions": ["Pakistan"],
            "languages": ["Urdu", "Roman Urdu"],
            "filters": ["Block NSFW", "Block spoilers"],
        }
        meme_center.save_preferences(123, prefs)
        self.assertEqual(meme_center.load_preferences(123), prefs)

    def test_region_and_language_sources_do_not_mix(self):
        prefs = {
            "categories": ["General Internet"],
            "regions": ["Pakistan"],
            "languages": ["Urdu", "Roman Urdu"],
            "filters": ["Block NSFW", "Block spoilers"],
        }
        self.assertEqual(set(meme_center._candidate_sources(prefs)), {"chutyapa", "PakMemeistan"})

    def test_incompatible_region_and_language_returns_no_sources(self):
        prefs = {
            "categories": ["General Internet"],
            "regions": ["USA"],
            "languages": ["Urdu"],
            "filters": ["Block NSFW", "Block spoilers"],
        }
        self.assertEqual(meme_center._candidate_sources(prefs), [])

    def test_dark_humor_requires_opt_in(self):
        prefs = {
            "categories": ["Dark Humor"],
            "regions": ["USA"],
            "languages": ["English"],
            "filters": ["Block NSFW", "Block spoilers"],
        }
        self.assertEqual(meme_center._candidate_sources(prefs), [])
        prefs["filters"].append("Allow dark humor")
        self.assertEqual(meme_center._candidate_sources(prefs), ["darkmemes"])

    def test_favorites_are_user_specific_and_can_be_removed(self):
        meme = {
            "post_url": "https://redd.it/example",
            "image_url": "https://i.redd.it/example.jpg",
            "title": "Example meme",
            "subreddit": "memes",
        }
        self.assertTrue(meme_center.add_favorite(10, meme))
        self.assertFalse(meme_center.add_favorite(10, meme))
        self.assertEqual(len(meme_center.list_favorites(10)), 1)
        self.assertEqual(meme_center.list_favorites(11), [])
        self.assertTrue(meme_center.remove_favorite(10, meme["post_url"]))
        self.assertEqual(meme_center.list_favorites(10), [])

    def test_discord_views_build_with_expected_controls(self):
        prefs = {
            "categories": ["General Internet"],
            "regions": ["USA"],
            "languages": ["English"],
            "filters": ["Block NSFW", "Block spoilers"],
        }
        meme = {
            "post_url": "https://redd.it/example",
            "image_url": "https://i.redd.it/example.jpg",
            "title": "Example meme",
            "subreddit": "memes",
        }
        feed = meme_center.MemeFeedView(1, 10, prefs, meme)
        self.assertEqual(len(feed.children), 3)
        favorites = meme_center.FavoritesView(10, [meme])
        self.assertGreaterEqual(len(favorites.children), 4)
        favorites._refresh_items()
        self.assertGreaterEqual(len(favorites.children), 4)

    def test_seen_history_is_user_specific(self):
        meme_center.record_seen(10, "https://redd.it/example")
        self.assertTrue(meme_center._was_seen(10, "https://redd.it/example"))
        self.assertFalse(meme_center._was_seen(11, "https://redd.it/example"))


if __name__ == "__main__":
    unittest.main()
