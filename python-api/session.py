import time

SESSION_TTL = 600  # 10 minutes


class SessionStore:
    def __init__(self, ttl=SESSION_TTL):
        self._sessions = {}
        self._ttl = ttl

    def get(self, session_id):
        if not session_id or session_id not in self._sessions:
            return None
        entry = self._sessions[session_id]
        if time.time() > entry["expires_at"]:
            del self._sessions[session_id]
            return None
        return entry["context"]

    def update(self, session_id, context):
        if not session_id:
            return
        self._sessions[session_id] = {
            "context": context,
            "expires_at": time.time() + self._ttl,
        }

    def cleanup_expired(self):
        now = time.time()
        expired = [k for k, v in self._sessions.items() if now > v["expires_at"]]
        for k in expired:
            del self._sessions[k]
        return len(expired)

    @property
    def size(self):
        return len(self._sessions)
