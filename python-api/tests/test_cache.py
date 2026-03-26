import pytest
from cache import TTLCache
import time


def test_set_and_get():
    c = TTLCache(max_entries=10, ttl=60)
    c.set("k1", "v1")
    assert c.get("k1") == "v1"


def test_get_missing():
    c = TTLCache()
    assert c.get("nonexistent") is None


def test_ttl_expiry():
    c = TTLCache(max_entries=10, ttl=0.1)
    c.set("k1", "v1")
    assert c.get("k1") == "v1"
    time.sleep(0.15)
    assert c.get("k1") is None


def test_lru_eviction():
    c = TTLCache(max_entries=3, ttl=60)
    c.set("a", 1)
    c.set("b", 2)
    c.set("c", 3)
    c.set("d", 4)  # evicts "a"
    assert c.get("a") is None
    assert c.get("b") == 2


def test_cleanup_expired():
    c = TTLCache(max_entries=10, ttl=0.1)
    c.set("a", 1)
    c.set("b", 2)
    time.sleep(0.15)
    removed = c.cleanup_expired()
    assert removed == 2
    assert c.size == 0
