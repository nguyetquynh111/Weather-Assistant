"""Tests for the advice module."""

import pytest

from src.advice import (
    ADVICE_FALLBACK,
    SYSTEM_PROMPT,
    build_advice_prompt,
    format_weather_summary,
)


EVENT = {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston",
}

WEATHER = {
    "location": "Houston",
    "temperature": 92,
    "feels_like": 99,
    "condition": "Clouds",
    "description": "scattered clouds",
    "humidity": 70,
    "wind_speed": 8.5,
    "source": "OpenWeather",
}


def test_build_advice_prompt_includes_event_data() -> None:
    """Test that build_advice_prompt includes event data in the user prompt."""
    system, user = build_advice_prompt(EVENT, WEATHER)

    assert system == SYSTEM_PROMPT
    assert "school" in user  # title
    assert "morning 9am" in user  # start
    assert "afternoon 1pm" in user  # end
    assert "Houston" in user  # location


def test_build_advice_prompt_includes_weather_data() -> None:
    """Test that build_advice_prompt includes weather data in the user prompt."""
    system, user = build_advice_prompt(EVENT, WEATHER)

    assert "92" in user  # temperature
    assert "99" in user  # feels_like
    assert "Clouds" in user  # condition
    assert "scattered clouds" in user  # description
    assert "70" in user  # humidity
    assert "8.5" in user  # wind_speed


def test_build_advice_prompt_handles_none_weather() -> None:
    """Test that build_advice_prompt handles missing weather gracefully."""
    system, user = build_advice_prompt(EVENT, None)

    assert system == SYSTEM_PROMPT
    assert "Weather:" in user
    assert "unavailable" in user.lower()


def test_build_advice_prompt_includes_required_sections() -> None:
    """Test that build_advice_prompt includes all required output sections."""
    system, user = build_advice_prompt(EVENT, WEATHER)

    assert "1. Summary" in user
    assert "2. Weather Impact" in user
    assert "3. Preparation Advice" in user
    assert "4. Caveat" in user


def test_format_weather_summary_with_valid_weather() -> None:
    """Test that format_weather_summary produces valid output with weather data."""
    summary = format_weather_summary(WEATHER)

    assert "Houston" in summary
    assert "92" in summary
    assert "99" in summary
    assert "Clouds" in summary
    assert "scattered clouds" in summary
    assert "70" in summary
    assert "8.5" in summary


def test_format_weather_summary_with_none() -> None:
    """Test that format_weather_summary handles missing weather."""
    summary = format_weather_summary(None)

    assert "unavailable" in summary.lower()


def test_advice_fallback_contains_required_elements() -> None:
    """Test that the fallback advice includes required elements."""
    assert "could not" in ADVICE_FALLBACK.lower()
    assert "basic advice" in ADVICE_FALLBACK.lower()
    assert "umbrella" in ADVICE_FALLBACK.lower()
    assert "sunscreen" in ADVICE_FALLBACK.lower()
    assert "water" in ADVICE_FALLBACK.lower()


def test_system_prompt_contains_key_requirements() -> None:
    """Test that the system prompt includes key requirements."""
    assert "weather-aware personal assistant" in SYSTEM_PROMPT.lower()
    assert "do not invent" in SYSTEM_PROMPT.lower()
    assert "practical advice" in SYSTEM_PROMPT.lower()
    assert "emergency" not in SYSTEM_PROMPT.lower() or "safety-critical" in SYSTEM_PROMPT.lower()
