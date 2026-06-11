"""Synchronous HTTP client for XinLing Agent backend API."""
from backend.config import settings
import requests
import json


class APIClient:
    """Synchronous HTTP client for the XinLing Agent backend."""

    def __init__(self, base_url=None):
        self.base_url = base_url or "http://localhost:{}".format(settings.BACKEND_PORT)

    # --- Chat ---

    def send_message(self, session_id, message, stream=False):
        """Send a chat message and get the response."""
        r = requests.post(
            "{}/api/v1/chat".format(self.base_url),
            json={"session_id": session_id, "message": message, "stream": stream},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()

    # --- Session ---

    def list_sessions(self):
        """Get all sessions."""
        r = requests.get("{}/api/v1/sessions".format(self.base_url), timeout=10)
        r.raise_for_status()
        return r.json()

    def create_session(self, nickname="朋友", response_style="warm"):
        """Create a new session."""
        r = requests.post(
            "{}/api/v1/sessions".format(self.base_url),
            json={"nickname": nickname, "response_style": response_style},
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    def get_session(self, session_id):
        """Get session details."""
        r = requests.get(
            "{}/api/v1/sessions/{}".format(self.base_url, session_id), timeout=10
        )
        r.raise_for_status()
        return r.json()

    def delete_session(self, session_id):
        """Delete a session."""
        r = requests.delete(
            "{}/api/v1/sessions/{}".format(self.base_url, session_id), timeout=10
        )
        r.raise_for_status()
        return r.json()

    # --- Knowledge ---

    def get_knowledge_stats(self):
        """Get knowledge base statistics."""
        r = requests.get("{}/api/v1/knowledge/stats".format(self.base_url), timeout=10)
        r.raise_for_status()
        return r.json()

    def reload_knowledge(self):
        """Reload the knowledge base."""
        r = requests.post("{}/api/v1/knowledge/reload".format(self.base_url), timeout=30)
        r.raise_for_status()
        return r.json()

    # --- Report ---

    def generate_report(self, session_id, report_type="summary"):
        """Generate a counseling summary report."""
        r = requests.post(
            "{}/api/v1/report/generate".format(self.base_url),
            json={"session_id": session_id, "report_type": report_type},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()

    def get_report(self, session_id):
        """Get a previously generated report."""
        r = requests.get(
            "{}/api/v1/report/{}".format(self.base_url, session_id), timeout=10
        )
        r.raise_for_status()
        return r.json()

    # --- Health ---

    def health_check(self):
        """Check backend health."""
        r = requests.get("{}/api/v1/health".format(self.base_url), timeout=5)
        r.raise_for_status()
        return r.json()
