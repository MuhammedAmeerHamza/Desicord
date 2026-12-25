import hashlib
import hmac
import tempfile
import time
import unittest
from pathlib import Path

import voting


class VotingTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db = voting.DB_PATH
        voting.DB_PATH = Path(self.temp_dir.name) / "votes.db"

    def tearDown(self):
        voting.DB_PATH = self.original_db
        self.temp_dir.cleanup()

    def signed_header(self, body: bytes, secret: str, timestamp: int) -> str:
        digest = hmac.new(secret.encode(), str(timestamp).encode() + b"." + body, hashlib.sha256).hexdigest()
        return f"t={timestamp},v1={digest}"

    def test_valid_signature(self):
        body = b'{"type":"webhook.test"}'
        secret = "whs_test_secret"
        now = int(time.time())
        self.assertTrue(voting.verify_signature(body, self.signed_header(body, secret, now), secret, now=now))

    def test_invalid_body_and_stale_signature_rejected(self):
        body = b'{"type":"webhook.test"}'
        secret = "whs_test_secret"
        now = int(time.time())
        header = self.signed_header(body, secret, now)
        self.assertFalse(voting.verify_signature(body + b" ", header, secret, now=now))
        self.assertFalse(voting.verify_signature(body, header, secret, now=now + 301))
        self.assertFalse(voting.verify_signature(body, header, "", now=now))

    def test_vote_is_idempotent_and_weighted_points_are_persistent(self):
        self.assertTrue(voting.record_vote("vote-1", "12345", 2, "2026-12-26T00:00:00Z"))
        self.assertFalse(voting.record_vote("vote-1", "12345", 2, "2026-12-26T00:00:00Z"))
        self.assertEqual(voting.get_vote_stats("12345"), (1, 2))
        self.assertEqual(voting.get_points("12345"), 20)
        self.assertEqual(voting.get_leaderboard(), [(12345, 2)])

    def test_invalid_vote_weight_rejected(self):
        with self.assertRaises(ValueError):
            voting.record_vote("vote-2", "12345", 3, "2026-12-26T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
