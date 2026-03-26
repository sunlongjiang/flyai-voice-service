import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from intent import _keyword_fallback


def test_flight_intent():
    intent, _, _, _ = _keyword_fallback("北京到上海的机票")
    assert intent == "flight"


def test_hotel_intent():
    intent, _, _, _ = _keyword_fallback("三亚五星级酒店")
    assert intent == "hotel"


def test_poi_intent():
    intent, _, _, _ = _keyword_fallback("故宫门票")
    assert intent == "poi"


def test_combined_intent():
    intent, _, _, _ = _keyword_fallback("三亚旅游")
    assert intent == "combined"


def test_general_intent():
    intent, _, _, _ = _keyword_fallback("你好")
    assert intent == "general"


def test_airport_not_flight():
    intent, _, _, _ = _keyword_fallback("机场附近的酒店")
    assert intent == "hotel"
