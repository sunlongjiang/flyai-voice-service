import pytest
from session import SessionStore
import time


def test_new_session():
    s = SessionStore(ttl=60)
    assert s.get("sess-1") is None


def test_update_and_get():
    s = SessionStore(ttl=60)
    s.update("sess-1", {"query": "三亚酒店", "intent": "hotel"})
    ctx = s.get("sess-1")
    assert ctx["query"] == "三亚酒店"
    assert ctx["intent"] == "hotel"


def test_session_expiry():
    s = SessionStore(ttl=0.1)
    s.update("sess-1", {"query": "test"})
    assert s.get("sess-1") is not None
    time.sleep(0.15)
    assert s.get("sess-1") is None


def test_empty_session_id():
    s = SessionStore(ttl=60)
    s.update("", {"query": "test"})
    assert s.get("") is None


def test_cleanup():
    s = SessionStore(ttl=0.1)
    s.update("a", {"q": 1})
    s.update("b", {"q": 2})
    time.sleep(0.15)
    removed = s.cleanup_expired()
    assert removed == 2
    assert s.size == 0
