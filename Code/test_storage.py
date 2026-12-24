
import sys
import unittest
import tempfile
from pathlib import Path

# Them thu muc Code vao Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import storage


class TestStorage(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_db_path = storage.DB_PATH
        storage.DB_PATH = Path(self.temp_dir.name) / "test.db"
        storage.init_db()

    def tearDown(self):
        storage.DB_PATH = self.old_db_path
        self.temp_dir.cleanup()

    def test_save_and_history(self):
        msg = {
            "type": "chat",
            "message_id": "msg001",
            "sender_id": "peer_A",
            "sender_name": "Alice",
            "avatar": "",
            "content": "Hello",
            "reply_to": None,
            "forwarded_from": None,
            "timestamp": 123456.0
        }

        storage.save("peer_A", msg)

        self.assertEqual(storage.history("peer_A"), [msg])

    def test_history_separates_peers(self):
        storage.save("peer_A", {"content": "Hello A"})
        storage.save("peer_B", {"content": "Hello B"})

        self.assertEqual(
            storage.history("peer_A")[0]["content"],
            "Hello A"
        )

        self.assertEqual(
            storage.history("peer_B")[0]["content"],
            "Hello B"
        )

    def test_invalid_peer_id(self):
        with self.assertRaises(ValueError):
            storage.save("", {"content": "Hello"})

    def test_invalid_message_type(self):
        with self.assertRaises(ValueError):
            storage.save("peer_A", "Hello")

    def test_missing_content(self):
        with self.assertRaises(ValueError):
            storage.save("peer_A", {"sender_id": "peer_A"})

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            storage.save(
                "peer_A",
                {"content": "Hello", "timestamp": True}
            )

    def test_clear_history(self):
        storage.save("peer_A", {"content": "Hello"})
        storage.clear_history("peer_A")

        self.assertEqual(storage.history("peer_A"), [])

    def test_history_survives_reinitialization(self):
        storage.save("peer_A", {"content": "Persistent message"})

        storage.init_db()

        self.assertEqual(
            storage.history("peer_A")[0]["content"],
            "Persistent message"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
