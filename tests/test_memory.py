"""Unit tests for SQLite conversation memory manager."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memory.database import Database
from memory.conversation_manager import ConversationManager


def test_database_and_conversation_manager():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "test_memory.db"
        db = Database(db_file)
        cm = ConversationManager(db)

        # 1. Initial session should exist
        session_id = cm.get_active_session_id()
        assert session_id is not None

        # 2. Add messages
        cm.add_message("user", "Hello there!")
        cm.add_message("assistant", "Hi! How can I help you today?")
        cm.add_message("user", "What is Python?")
        cm.add_message("assistant", "Python is a popular programming language.")

        # 3. Retrieve recent messages
        messages = cm.get_recent_messages(limit=10)
        assert len(messages) == 4
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Hello there!"
        assert messages[1]["role"] == "assistant"
        assert messages[3]["content"] == "Python is a popular programming language."

        # 4. Limit testing
        limit_msgs = cm.get_recent_messages(limit=2)
        assert len(limit_msgs) == 2
        assert limit_msgs[0]["content"] == "What is Python?"
        assert limit_msgs[1]["content"] == "Python is a popular programming language."

        # 5. Clear session
        cm.clear_session()
        assert len(cm.get_recent_messages()) == 0

        # 6. Create new session and verify isolation
        new_sid = cm.create_session("Second Session")
        assert new_sid != session_id
        cm.add_message("user", "Message in session 2", session_id=new_sid)

        assert len(cm.get_recent_messages(session_id=new_sid)) == 1
        assert len(cm.get_recent_messages(session_id=session_id)) == 0

        sessions = cm.get_all_sessions()
        assert len(sessions) == 2


if __name__ == "__main__":
    test_database_and_conversation_manager()
    print("test_memory: ALL PASSED")
