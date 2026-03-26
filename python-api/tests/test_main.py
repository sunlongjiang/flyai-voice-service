import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from summarizer import summarize_results


def test_flight_summary():
    result = {"success": True, "data": {"flights": [1, 2, 3]}}
    s = summarize_results("flight", result)
    assert "3" in s
    assert "航班" in s


def test_hotel_summary():
    result = {"success": True, "data": {"hotels": [1, 2]}}
    s = summarize_results("hotel", result)
    assert "2" in s
    assert "酒店" in s


def test_empty_result():
    result = {"success": True, "data": {}}
    s = summarize_results("flight", result)
    assert "未找到" in s or "没有" in s or "完成" in s


def test_failed_result():
    result = {"success": False, "error": "timeout"}
    s = summarize_results("general", result)
    assert "抱歉" in s or "未找到" in s


def test_combined_summary():
    result = {
        "success": True,
        "data": {
            "flight": {"success": True, "data": {"items": [1, 2]}},
            "hotel": {"success": True, "data": {"items": [1]}},
            "poi": {"success": False},
        },
    }
    s = summarize_results("combined", result)
    assert "航班" in s or "酒店" in s
