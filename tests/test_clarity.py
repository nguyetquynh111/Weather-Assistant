import json
from unittest.mock import Mock, patch

import pytest

from src.clarity import assess_event_clarity, is_event_clear


CLEAR_EVENT = {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston",
}

UNCLEAR_EVENT = {
    "title": "meeting",
    "start": "later",
    "end": "sometime",
    "location": "there",
}


def test_assess_event_clarity_returns_clear_with_verified_location() -> None:
    """Test that a clear event with verified location returns is_clear=True."""
    clarity_result = {
        "is_clear": True,
        "reasons": [],
        "unclear_fields": [],
    }

    with patch("src.clarity.check_event_clarity", return_value=clarity_result):
        with patch("src.clarity.get_weather", return_value={"location": "Houston"}):
            is_clear, reasons, unclear_fields = assess_event_clarity(CLEAR_EVENT)

    assert is_clear is True
    assert reasons == []
    assert unclear_fields == []


def test_assess_event_clarity_adds_location_to_unclear_if_weather_fails() -> None:
    """Test that a clear event becomes unclear if location cannot be verified."""
    clarity_result = {
        "is_clear": True,
        "reasons": [],
        "unclear_fields": [],
    }

    with patch("src.clarity.check_event_clarity", return_value=clarity_result):
        with patch("src.clarity.get_weather", return_value=None):
            is_clear, reasons, unclear_fields = assess_event_clarity(CLEAR_EVENT)

    assert is_clear is False
    assert "location" in unclear_fields
    assert any("Houston" in r for r in reasons)


def test_assess_event_clarity_returns_unclear_event() -> None:
    """Test that an unclear event returns is_clear=False."""
    clarity_result = {
        "is_clear": False,
        "reasons": ["Start time is too vague."],
        "unclear_fields": ["start"],
    }

    with patch("src.clarity.check_event_clarity", return_value=clarity_result):
        is_clear, reasons, unclear_fields = assess_event_clarity(UNCLEAR_EVENT)

    assert is_clear is False
    assert len(reasons) > 0
    assert "start" in unclear_fields


def test_assess_event_clarity_handles_llm_error() -> None:
    """Test that LLM errors return safe result."""
    from src.llm_client import LLMClientError

    with patch("src.clarity.check_event_clarity", side_effect=LLMClientError("LLM failed")):
        is_clear, reasons, unclear_fields = assess_event_clarity(CLEAR_EVENT)

    assert is_clear is False
    assert len(reasons) > 0
    assert unclear_fields == []


def test_is_event_clear_returns_simple_interface() -> None:
    """Test that is_event_clear returns only is_clear and reasons."""
    clarity_result = {
        "is_clear": True,
        "reasons": [],
        "unclear_fields": [],
    }

    with patch("src.clarity.check_event_clarity", return_value=clarity_result):
        with patch("src.clarity.get_weather", return_value={"location": "Houston"}):
            is_clear, reasons = is_event_clear(CLEAR_EVENT)

    assert is_clear is True
    assert reasons == []


def test_assess_event_clarity_skips_weather_check_if_location_already_unclear() -> None:
    """Test that weather verification is skipped if location is already marked unclear."""
    clarity_result = {
        "is_clear": False,
        "reasons": ["Location is unclear"],
        "unclear_fields": ["location"],
    }

    with patch("src.clarity.check_event_clarity", return_value=clarity_result):
        with patch("src.clarity.get_weather") as mock_weather:
            is_clear, reasons, unclear_fields = assess_event_clarity(CLEAR_EVENT)

    assert is_clear is False
    # Weather check should NOT be called
    mock_weather.assert_not_called()
    assert "location" in unclear_fields
