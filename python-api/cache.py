import time
from collections import OrderedDict

MAX_ENTRIES = 1000
DEFAULT_TTL = 300  # 5 minutes


class TTLCache:
    def __init__(self, max_entries=MAX_ENTRIES, ttl=DEFAULT_TTL):
        self._cache = OrderedDict()
        self._max_entries = max_entries
        self._ttl = ttl

    def get(self, key):
        if key not in self._cache:
            return None
        value, expires_at = self._cache[key]
        if time.time() > expires_at:
            del self._cache[key]
            return None
        self._cache.move_to_end(key)
        return value

    def set(self, key, value):
        if key in self._cache:
            del self._cache[key]
        elif len(self._cache) >= self._max_entries:
            self._cache.popitem(last=False)
        self._cache[key] = (value, time.time() + self._ttl)

    def clear(self):
        self._cache.clear()

    def cleanup_expired(self):
        now = time.time()
        expired = [k for k, (_, exp) in self._cache.items() if now > exp]
        for k in expired:
            del self._cache[k]
        return len(expired)

    @property
    def size(self):
        return len(self._cache)
