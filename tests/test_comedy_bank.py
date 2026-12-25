import unittest

from comedy_bank import (
    CHAI_JOKES,
    FRIEND_ROASTS,
    pick_chai_joke,
    pick_friend_roast,
)


class ComedyBankTests(unittest.TestCase):
    def test_exact_bank_sizes_and_uniqueness(self):
        self.assertEqual(len(CHAI_JOKES), 1200)
        self.assertEqual(len(set(CHAI_JOKES)), 1200)
        self.assertEqual(len(FRIEND_ROASTS), 1200)
        self.assertEqual(len(set(FRIEND_ROASTS)), 1200)

    def test_chai_picker_avoids_recent_repeats(self):
        picks = [pick_chai_joke() for _ in range(100)]
        self.assertEqual(len(set(picks)), 100)

    def test_roast_picker_avoids_recent_repeats(self):
        picks = [pick_friend_roast() for _ in range(100)]
        self.assertEqual(len(set(picks)), 100)

    def test_roasts_are_plain_text_and_safe_to_format(self):
        self.assertTrue(all(isinstance(line, str) and line.strip() for line in FRIEND_ROASTS))
        self.assertTrue(all(isinstance(line, str) and line.strip() for line in CHAI_JOKES))


if __name__ == "__main__":
    unittest.main()
