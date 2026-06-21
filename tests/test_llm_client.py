import json
from unittest.mock import Mock, patch

import pytest
import requests

from src.config import REQUIRED_OPENROUTER_MODEL, Settings
from src.llm_client import (
    LLMClientError,
    MAX_COMPLETION_TOKENS,
    OPENROUTER_URL,
    REQUEST_TIMEOUT_SECONDS,
    check_event_clarity,
    generate_llm_advice,
    request_chat_completion,
)


SETTINGS = Settings(
    openweather_api_key="weather-secret",
    openrouter_api_key="router-secret",
    openrouter_model=REQUIRED_OPENROUTER_MODEL,
)
MESSAGES = [{"role": "user", "content": "Check this event."}]
RESPONSE_FORMAT = {"type": "json_object"}
EVENT = {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston",
}


def test_request_chat_completion_returns_assistant_content() -> None:
    response = Mock()
    response.json.return_value = {
        "choices": [{"message": {"content": '{"is_clear": true}'}}]
    }

    with patch("src.llm_client.requests.post", return_value=response) as post:
        content = request_chat_completion(MESSAGES, RESPONSE_FORMAT, SETTINGS)

    assert content == '{"is_clear": true}'
    post.assert_called_once_with(
        OPENROUTER_URL,
        headers={
            "Authorization": "Bearer router-secret",
            "Content-Type": "application/json",
        },
        json={
            "model": REQUIRED_OPENROUTER_MODEL,
            "messages": MESSAGES,
            "response_format": RESPONSE_FORMAT,
            "max_tokens": MAX_COMPLETION_TOKENS,
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )


def test_request_chat_completion_handles_timeout_without_leaking_secret() -> None:
    with patch(
        "src.llm_client.requests.post",
        side_effect=requests.Timeout("router-secret"),
    ):
        with pytest.raises(LLMClientError) as error:
            request_chat_completion(MESSAGES, RESPONSE_FORMAT, SETTINGS)

    assert "timed out" in str(error.value)
    assert "router-secret" not in str(error.value)


def test_request_chat_completion_rejects_malformed_response() -> None:
    response = Mock()
    response.json.return_value = {"choices": []}

    with patch("src.llm_client.requests.post", return_value=response):
        with pytest.raises(LLMClientError, match="malformed response"):
            request_chat_completion(MESSAGES, RESPONSE_FORMAT, SETTINGS)


def test_check_event_clarity_returns_clear_event() -> None:
    """Test that a clear event returns is_clear=True with no reasons."""
    clarity_result = json.dumps(
        {"is_clear": True, "reasons": [], "unclear_fields": []}
    )
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": clarity_result}}]
    }

    with patch("src.llm_client.requests.post", return_value=response):
        result = check_event_clarity(EVENT, SETTINGS)

    assert result["is_clear"] is True
    assert result["reasons"] == []
    assert result["unclear_fields"] == []


def test_check_event_clarity_returns_unclear_event() -> None:
    """Test that an unclear event returns is_clear=False with reasons and unclear_fields."""
    clarity_result = json.dumps(
        {
            "is_clear": False,
            "reasons": ["Start time 'later' is too vague."],
            "unclear_fields": ["start"],
        }
    )
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": clarity_result}}]
    }

    with patch("src.llm_client.requests.post", return_value=response):
        result = check_event_clarity(EVENT, SETTINGS)

    assert result["is_clear"] is False
    assert "later" in result["reasons"][0]
    assert "start" in result["unclear_fields"]


def test_check_event_clarity_retries_on_json_decode_error() -> None:
    """Test that check_event_clarity retries once on JSON decode, then returns safe result."""
    bad_response = Mock()
    bad_response.raise_for_status.return_value = None
    bad_response.json.return_value = {
        "choices": [{"message": {"content": "not valid json {{"}}]
    }
    good_response = Mock()
    good_response.raise_for_status.return_value = None
    good_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "is_clear": True,
                            "reasons": [],
                            "unclear_fields": [],
                        }
                    )
                }
            }
        ]
    }

    with patch("src.llm_client.requests.post", side_effect=[bad_response, good_response]):
        result = check_event_clarity(EVENT, SETTINGS)

    assert result["is_clear"] is True
    assert result["unclear_fields"] == []


def test_check_event_clarity_returns_safe_result_on_double_failure() -> None:
    """Test that check_event_clarity returns safe unavailable result after two failures."""
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": "not valid json {{"}}]
    }

    with patch("src.llm_client.requests.post", return_value=response):
        result = check_event_clarity(EVENT, SETTINGS)

    # Safe result has is_clear=False, a reason, but empty unclear_fields
    assert result["is_clear"] is False
    assert len(result["reasons"]) > 0
    assert result["unclear_fields"] == []


def test_check_event_clarity_rejects_invalid_response_structure() -> None:
    """Test that malformed response structures return safe result after retry."""
    # Missing is_clear field
    bad_result = json.dumps({"reasons": [], "unclear_fields": []})
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": bad_result}}]
    }

    with patch("src.llm_client.requests.post", return_value=response):
        result = check_event_clarity(EVENT, SETTINGS)

    # Should return safe unavailable result
    assert result["is_clear"] is False
    assert result["unclear_fields"] == []


def test_check_event_clarity_rejects_invalid_unclear_fields() -> None:
    """Test that invalid field names in unclear_fields are rejected."""
    bad_result = json.dumps(
        {
            "is_clear": False,
            "reasons": ["Something is unclear"],
            "unclear_fields": ["title", "invalid_field"],  # title is not a valid unclear field
        }
    )
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": bad_result}}]
    }

    with patch("src.llm_client.requests.post", return_value=response):
        result = check_event_clarity(EVENT, SETTINGS)

    # Should return safe unavailable result
    assert result["is_clear"] is False
    assert result["unclear_fields"] == []


def test_generate_llm_advice_returns_formatted_advice_with_weather() -> None:
    """Test that generate_llm_advice returns formatted advice with weather data."""
    advice_text = "Summary:\nBring an umbrella.\n\nWeather Impact:\nRain expected.\n\nPreparation Advice:\nWear rain gear.\n\nCaveat:\nWeather may change."
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": advice_text}}]
    }

    weather = {
        "location": "Houston",
        "temperature": 92,
        "feels_like": 99,
        "condition": "Clouds",
        "description": "scattered clouds",
        "humidity": 70,
        "wind_speed": 8.5,
        "source": "OpenWeather",
    }

    with patch("src.llm_client.requests.post", return_value=response):
        advice = generate_llm_advice(EVENT, weather, SETTINGS)

    assert "Summary:" in advice or "Bring an umbrella" in advice
    assert "Weather Impact:" in advice or "Rain" in advice


def test_generate_llm_advice_handles_none_weather() -> None:
    """Test that generate_llm_advice handles missing weather gracefully."""
    advice_text = "Summary:\nWeather is unavailable.\n\nWeather Impact:\nNot available.\n\nPreparation Advice:\nCarry umbrella anyway.\n\nCaveat:\nCheck weather manually."
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": advice_text}}]
    }

    with patch("src.llm_client.requests.post", return_value=response):
        advice = generate_llm_advice(EVENT, None, SETTINGS)

    assert len(advice) > 0
    # Should contain advice text
    assert "Summary:" in advice or "Weather is unavailable" in advice


def test_generate_llm_advice_returns_fallback_on_llm_error() -> None:
    """Test that generate_llm_advice returns fallback when LLM fails."""
    with patch(
        "src.llm_client.requests.post",
        side_effect=requests.RequestException("Network error"),
    ):
        advice = generate_llm_advice(EVENT, None, SETTINGS)

    advice_lower = advice.lower()
    assert "could not" in advice_lower
    assert "basic advice" in advice_lower
    assert "umbrella" in advice_lower
    assert "sunscreen" in advice_lower


def test_generate_llm_advice_includes_event_and_weather_in_prompt() -> None:
    """Test that the advice prompt includes event and weather data."""
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": "Some advice"}}]
    }

    weather = {
        "location": "Houston",
        "temperature": 92,
        "feels_like": 99,
        "condition": "Clouds",
        "description": "scattered clouds",
        "humidity": 70,
        "wind_speed": 8.5,
        "source": "OpenWeather",
    }

    with patch("src.llm_client.requests.post", return_value=response) as mock_post:
        generate_llm_advice(EVENT, weather, SETTINGS)

    # Verify the post was called
    assert mock_post.called
    call_args = mock_post.call_args
    body = call_args[1]["json"]
    messages = body["messages"]

    # Find the user message
    user_message = next(m for m in messages if m["role"] == "user")
    assert "school" in user_message["content"]  # Event title
    assert "morning 9am" in user_message["content"]  # Event start
    assert "Houston" in user_message["content"]  # Location and weather
    assert "92" in user_message["content"]  # Temperature


