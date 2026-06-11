"""JSON file-based session persistence manager."""
import json
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages conversation sessions as JSON files.

    Each session is stored as a separate JSON file with:
    - Session metadata (created_at, updated_at, nickname, response_style)
    - Message history (list of {role, content, timestamp, tool_calls})
    - Optional compressed summary for long conversations
    """

    def __init__(self, sessions_dir = None):
        if sessions_dir is None:
            self.sessions_dir = settings.SESSION_DIR
        else:
            self.sessions_dir = Path(sessions_dir)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def _session_path(self, session_id: str) -> Path:
        """Get the file path for a session."""
        # Sanitize session_id for filename safety
        safe_id = session_id.replace("/", "_").replace("\\", "_")
        return self.sessions_dir / f"{safe_id}.json"

    def create(
        self,
        nickname: str = "朋友",
        response_style: str = "warm",
    ) -> dict:
        """Create a new session.

        Args:
            nickname: User's preferred name.
            response_style: 'warm', 'professional', or 'brief'.

        Returns:
            Session data dict.
        """
        session_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        session_data = {
            "session_id": session_id,
            "created_at": now,
            "updated_at": now,
            "metadata": {
                "user_nickname": nickname,
                "response_style": response_style,
                "total_messages": 0,
                "thinking_rounds_total": 0,
                "disclaimer_shown": False,
            },
            "messages": [],
            "compressed_summary": None,
        }

        self._save(session_id, session_data)
        logger.info(f"Session created: {session_id[:8]}...")
        return session_data

    def get(self, session_id: str) -> Optional[dict]:
        """Get a session by ID.

        Args:
            session_id: Session UUID.

        Returns:
            Session data dict, or None if not found.
        """
        path = self._session_path(session_id)
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Failed to read session {session_id[:8]}...: {e}")
            return None

    def get_or_create(
        self,
        session_id: str,
        nickname: str = "朋友",
        response_style: str = "warm",
    ) -> dict:
        """Get an existing session or create a new one.

        Args:
            session_id: Session UUID (or empty to create new).
            nickname: Used only if creating new session.
            response_style: Used only if creating new session.

        Returns:
            Session data dict.
        """
        if session_id and session_id.strip():
            session = self.get(session_id)
            if session:
                return session

        return self.create(nickname=nickname, response_style=response_style)

    def update(
        self,
        session_id: str,
        messages: Optional[List[dict]] = None,
        compressed_summary: Optional[str] = None,
        metadata_updates: Optional[dict] = None,
    ) -> Optional[dict]:
        """Update a session with new messages or metadata.

        Args:
            session_id: Session UUID.
            messages: New complete message list.
            compressed_summary: Updated compression summary.
            metadata_updates: Dict of metadata fields to update.

        Returns:
            Updated session data, or None if session not found.
        """
        session = self.get(session_id)
        if session is None:
            return None

        if messages is not None:
            session["messages"] = messages
            session["metadata"]["total_messages"] = len(messages)

        if compressed_summary is not None:
            session["compressed_summary"] = compressed_summary

        if metadata_updates:
            for key, value in metadata_updates.items():
                session["metadata"][key] = value

        session["updated_at"] = datetime.now().isoformat()
        self._save(session_id, session)
        return session

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: Optional[List[dict]] = None,
    ) -> Optional[dict]:
        """Add a single message to a session.

        Args:
            session_id: Session UUID.
            role: 'human' or 'ai'.
            content: Message content.
            tool_calls: Optional tool call metadata.

        Returns:
            Updated session data, or None if not found.
        """
        session = self.get(session_id)
        if session is None:
            return None

        msg = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }
        if tool_calls:
            msg["tool_calls"] = tool_calls

        session["messages"].append(msg)
        session["metadata"]["total_messages"] = len(session["messages"])
        session["updated_at"] = datetime.now().isoformat()

        self._save(session_id, session)
        return session

    def list_all(self) -> List[dict]:
        """List all sessions with summary info.

        Returns:
            List of session summary dicts, sorted by updated_at descending.
        """
        sessions = []
        for filepath in self.sessions_dir.glob("*.json"):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)

                messages = data.get("messages", [])
                last_msg = messages[-1]["content"] if messages else None
                # Truncate last message for preview
                if last_msg and len(last_msg) > 50:
                    last_msg = last_msg[:50] + "..."

                sessions.append({
                    "session_id": data["session_id"],
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                    "last_message": last_msg,
                    "message_count": len(messages),
                    "user_nickname": data.get("metadata", {}).get("user_nickname", "朋友"),
                })
            except Exception as e:
                logger.warning(f"Error reading session file {filepath}: {e}")

        # Sort by updated_at descending
        sessions.sort(key=lambda s: s["updated_at"], reverse=True)
        return sessions

    def delete(self, session_id: str) -> bool:
        """Delete a session.

        Args:
            session_id: Session UUID.

        Returns:
            True if deleted, False if not found.
        """
        path = self._session_path(session_id)
        if not path.exists():
            return False
        os.remove(path)
        logger.info(f"Session deleted: {session_id[:8]}...")
        return True

    def _save(self, session_id: str, data: dict) -> None:
        """Save session data to JSON file."""
        path = self._session_path(session_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)


# Global singleton
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get or create the global session manager instance."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
