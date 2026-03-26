import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from client import CircuitBreaker


def test_circuit_starts_closed():
    cb = CircuitBreaker(threshold=3, recovery_timeout=1)
    assert cb.is_open() is False


def test_circuit_opens_after_threshold():
    cb = CircuitBreaker(threshold=3, recovery_timeout=1)
    cb.record_failure()
    cb.record_failure()
    assert cb.is_open() is False
    cb.record_failure()
    assert cb.is_open() is True


def test_circuit_recovers():
    import time
    cb = CircuitBreaker(threshold=2, recovery_timeout=0.1)
    cb.record_failure()
    cb.record_failure()
    assert cb.is_open() is True
    time.sleep(0.15)
    assert cb.is_open() is False


def test_success_resets():
    cb = CircuitBreaker(threshold=3, recovery_timeout=1)
    cb.record_failure()
    cb.record_failure()
    cb.record_success()
    assert cb.failure_count == 0
    cb.record_failure()
    assert cb.is_open() is False
