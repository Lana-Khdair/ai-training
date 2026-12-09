
import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

from chatbot import memory


class TestMemory(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_patch = patch.object(
            memory,
            "MEMORY_DB_PATH",
            Path(self.temp_dir.name) / "test_memory.db"
        )

        self.db_patch.start()
        memory.init_db()

    def tearDown(self):
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def test_session_creation(self):

        session_id = memory.get_or_create_session()
        data = memory.load_memory(session_id)

        self.assertEqual(data["summary"], "")
        self.assertEqual(data["history"], [])

    def test_session_reuse(self):

        session_id = memory.get_or_create_session()

        self.assertEqual(
            memory.get_or_create_session(session_id),
            session_id
        )

    def test_session_isolation(self):

        first = memory.get_or_create_session()
        second = memory.get_or_create_session()

        memory.save_turn(
            first,
            "Show me burgers",
            "Here are some burgers",
            "Customer wants burgers"
        )

        self.assertNotEqual(first, second)

        self.assertEqual(
            memory.load_memory(second)["summary"],
            ""
        )

        self.assertEqual(
            memory.load_memory(second)["history"],
            []
        )

    def test_session_expiration(self):

        with patch("chatbot.memory.time.time",
                   return_value=1000):

            session_id = memory.get_or_create_session()

        with patch("chatbot.memory.time.time",
                   return_value=2801):

            new_session = memory.get_or_create_session(
                session_id
            )

        self.assertNotEqual(session_id, new_session)

        self.assertEqual(
            memory.load_memory(new_session)["summary"],
            ""
        )

    def test_sliding_timeout(self):

        with patch("chatbot.memory.time.time",
                   return_value=1000):

            session_id = memory.get_or_create_session()

        # Customer sends another message after 20 min
        with patch("chatbot.memory.time.time",
                   return_value=2200):

            memory.save_turn(
                session_id,
                "Show me pizza",
                "Here are some pizzas",
                "Customer wants pizza"
            )

        # Another 20 min later
        with patch("chatbot.memory.time.time",
                   return_value=3400):

            self.assertEqual(
                memory.get_or_create_session(session_id),
                session_id
            )

    def test_recent_history(self):

        session_id = memory.get_or_create_session()

        for i in range(5):

            memory.save_turn(
                session_id,
                f"Question {i}",
                f"Answer {i}",
                f"Summary {i}"
            )

        data = memory.load_memory(session_id)

        # Only the last 3 turns (6 messages)
        self.assertEqual(len(data["history"]), 6)

        self.assertEqual(
            data["history"][0]["content"],
            "Question 2"
        )

        self.assertEqual(
            data["history"][-1]["content"],
            "Answer 4"
        )

        self.assertEqual(
            data["summary"],
            "Summary 4"
        )


if __name__ == "__main__":
    unittest.main()
