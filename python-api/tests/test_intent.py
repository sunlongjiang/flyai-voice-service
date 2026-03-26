import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from intent import detect_intent, is_followup, rewrite_query


def test_flight_intent():
    intent, _ = detect_intent("北京到上海的机票")
    assert intent == "flight"


def test_hotel_intent():
    intent, _ = detect_intent("三亚五星级酒店")
    assert intent == "hotel"


def test_poi_intent():
    intent, _ = detect_intent("故宫门票")
    assert intent == "poi"


def test_combined_intent():
    intent, _ = detect_intent("三亚旅游")
    assert intent == "combined"


def test_general_intent():
    intent, _ = detect_intent("你好")
    assert intent == "general"


def test_airport_not_flight():
    intent, _ = detect_intent("机场附近的酒店")
    assert intent == "hotel"


def test_is_followup_positive():
    ctx = {"query": "三亚酒店", "intent": "hotel"}
    assert is_followup("便宜点的呢", ctx) is True


def test_is_followup_negative():
    ctx = {"query": "三亚酒店", "intent": "hotel"}
    assert is_followup("北京机票", ctx) is False


def test_is_followup_no_context():
    assert is_followup("便宜点的", None) is False


def test_rewrite_query():
    ctx = {"query": "三亚酒店", "intent": "hotel"}
    result = rewrite_query("便宜点的", ctx)
    assert "三亚酒店" in result
    assert "便宜点的" in result
