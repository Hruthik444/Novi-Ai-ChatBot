"""Manages conversation sessions and message history in SQLite."""

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from memory.database import Database


class ConversationManager:
    """High-level conversation manager for creating, storing, and loading chat history."""

    def __init__(self, db: Optional[Database] = None) -> None:
        self.db = db or Database()
        self._current_session_id: Optional[str] = None
        self._ensure_active_session()

    def _ensure_active_session(self) -> str:
        """Ensure an active session exists; load the most recent or create a new one."""
        with self.db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM sessions ORDER BY updated_at DESC LIMIT 1;")
            row = cursor.fetchone()
            if row:
                self._current_session_id = row["id"]
            else:
                self._current_session_id = self.create_session("Default Session")
        return self._current_session_id

    def get_active_session_id(self) -> str:
        if not self._current_session_id:
            return self._ensure_active_session()
        return self._current_session_id

    def create_session(self, title: str = "New Conversation") -> str:
        """Create a new chat session."""
        session_id = str(uuid.uuid4())
        now = datetime.now().isoformat()
        with self.db.connection() as conn:
            conn.execute(
                "INSERT INTO sessions (id, title, created_at, updated_at) VALUES (?, ?, ?, ?);",
                (session_id, title, now, now),
            )
        self._current_session_id = session_id
        return session_id

    def add_message(self, role: str, content: str, session_id: Optional[str] = None) -> int:
        """Store a message in the active or specified session."""
        sid = session_id or self.get_active_session_id()
        now = datetime.now().isoformat()
        with self.db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?);",
                (sid, role, content, now),
            )
            cursor.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?;",
                (now, sid),
            )
            return cursor.lastrowid

    def get_recent_messages(self, limit: int = 20, session_id: Optional[str] = None) -> List[Dict[str, str]]:
        """Retrieve recent messages for Ollama context or UI loading in chronological order."""
        sid = session_id or self.get_active_session_id()
        with self.db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT role, content, timestamp FROM messages
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?;
                """,
                (sid, limit),
            )
            rows = cursor.fetchall()
            return [{"role": r["role"], "content": r["content"], "timestamp": r["timestamp"]} for r in reversed(rows)]

    def clear_session(self, session_id: Optional[str] = None) -> None:
        """Delete all messages from the specified or active session."""
        sid = session_id or self.get_active_session_id()
        with self.db.connection() as conn:
            conn.execute("DELETE FROM messages WHERE session_id = ?;", (sid,))

    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """List all conversation sessions."""
        with self.db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, title, created_at, updated_at FROM sessions ORDER BY updated_at DESC;")
            return [dict(row) for row in cursor.fetchall()]
