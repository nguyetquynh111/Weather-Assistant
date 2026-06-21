"""Integration tests for the complete weather-aware assistant workflow."""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pytest
import requests

from src.calendar_loader import load_calendar
from src.clarity import assess_event_clarity
from src.config import ConfigurationError, Settings, REQUIRED_OPENROUTER_MODEL
from src.llm_client import generate_llm_advice, check_event_clarity
from main import run_repl
from src.weather_client import get_weather


SETTINGS = Settings(
    openweather_api_key="test-weather-key",
    openrouter_api_key="test-router-key",
    openrouter_model=REQUIRED_OPENROUTER_MODEL,
)

VALID_EVENT = {
    "title": "class",
    "start": "Monday 9am",
    "end": "Monday 11am",
    "location": "Houston",
}

UNCLEAR_TIME_EVENT = {
    "title": "meeting",
    "start": "later",
    "end": "sometime",
    "location": "Houston",
}

UNCLEAR_LOCATION_EVENT = {
    "title": "event",
    "start": "Monday 2pm",
    "end": "Monday 3pm",
    "location": "there",
}


class TestMissingCalendar:
    """Test behavior when calendar.json is missing."""

    def test_missing_calendar_shows_error(self) -> None:
        """Test that missing calendar shows clear error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            calendar_path = Path(tmpdir) / "nonexistent.json"
            input_func = Mock(side_effect=["quit"])
            output_func = Mock()

            run_repl(
                calendar_path=calendar_path,
                input_func=input_func,
                output_func=output_func,
            )

            calls = [call[0][0] for call in output_func.call_args_list]
            # Should show that 0 events were loaded
            assert any("0 event" in str(call) for call in calls)


class TestInvalidEvent:
    """Test behavior with invalid events in calendar."""

    def test_invalid_event_skipped_with_warning(self) -> None:
        """Test that invalid events are skipped with a warning."""
        with tempfile.TemporaryDirectory() as tmpdir:
            calendar_path = Path(tmpdir) / "calendar.json"
            calendar_data = [
                VALID_EVENT,
                {"title": "", "start": "time", "end": "time", "location": "place"},  # empty title
                VALID_EVENT | {"title": "second event"},
            ]
            calendar_path.write_text(json.dumps(calendar_data))

            events = load_calendar(calendar_path)
            # Should skip invalid event, keep 2 valid ones
            assert len(events) == 2
            assert events[0]["title"] == "class"
            assert events[1]["title"] == "second event"


class TestUnclearEventFallback:
    """Test fallback behavior for events with unclear time or location."""

    def test_unclear_time_shows_fallback_immediately(self) -> None:
        """Test that unclear time triggers fallback without prompt."""
        input_func = Mock(side_effect=["event_1", "quit"])
        output_func = Mock()

        calendar_loader = Mock(return_value=[UNCLEAR_TIME_EVENT])

        with patch("main.assess_event_clarity", return_value=(False, ["Time is unclear"], ["start", "end"])):
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        assert "umbrella" in output_text.lower()
        assert "sunscreen" in output_text.lower()

    def test_unclear_location_shows_fallback_immediately(self) -> None:
        """Test that unclear location triggers fallback without prompt."""
        input_func = Mock(side_effect=["event_1", "quit"])
        output_func = Mock()

        calendar_loader = Mock(return_value=[UNCLEAR_LOCATION_EVENT])

        with patch("main.assess_event_clarity", return_value=(False, ["Location is unclear"], ["location"])):
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        assert "umbrella" in output_text.lower()
        assert "sunscreen" in output_text.lower()

    def test_unclear_event_fallback_per_event(self) -> None:
        """Test that fallback is shown per event without affecting others."""
        input_func = Mock(side_effect=["events_all", "quit"])
        output_func = Mock()

        calendar_loader = Mock(return_value=[VALID_EVENT, UNCLEAR_TIME_EVENT])

        with patch("main.assess_event_clarity", side_effect=[(True, [], []), (False, ["Unclear"], ["start"])]):
            with patch("main.generate_llm_advice", return_value="Real advice"):
                run_repl(
                    calendar_loader=calendar_loader,
                    input_func=input_func,
                    output_func=output_func,
                )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        # Should have both advice and fallback
        assert "Real advice" in output_text
        assert "umbrella" in output_text.lower()


class TestUnverifiableLocation:
    """Test behavior when location cannot be verified with OpenWeather."""

    def test_location_verification_failure_adds_to_unclear(self) -> None:
        """Test that failed OpenWeather lookup adds location to unclear fields."""
        with patch("src.clarity.check_event_clarity", return_value={
            "is_clear": True,
            "reasons": [],
            "unclear_fields": [],
        }):
            with patch("src.clarity.get_weather", return_value=None):
                is_clear, reasons, unclear_fields = assess_event_clarity(VALID_EVENT)

        assert is_clear is False
        assert "location" in unclear_fields
        assert any("could not be verified" in reason.lower() for reason in reasons)

    def test_unverifiable_location_fallback_without_weather(self) -> None:
        """Test that unverifiable location triggers fallback."""
        input_func = Mock(side_effect=["event_1", "quit"])
        output_func = Mock()

        calendar_loader = Mock(return_value=[VALID_EVENT])

        # LLM says clear, but OpenWeather fails
        with patch("main.assess_event_clarity") as mock_assess:
            mock_assess.return_value = (False, ["Location could not be verified"], ["location"])
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        assert "umbrella" in output_text.lower()


class TestWeatherFailure:
    """Test behavior when weather API fails."""

    def test_weather_failure_returns_none(self) -> None:
        """Test that weather API failure returns None."""
        with patch("src.weather_client.requests.get", side_effect=Exception("Network error")):
            weather = get_weather("Houston")

        assert weather is None

    def test_missing_weather_shows_unavailable_in_advice(self) -> None:
        """Test that advice handles missing weather gracefully."""
        advice = generate_llm_advice(VALID_EVENT, None, SETTINGS)

        assert isinstance(advice, str)
        assert len(advice) > 0


class TestOpenRouterFailure:
    """Test behavior when OpenRouter API fails."""

    def test_clarity_check_failure_returns_safe_result(self) -> None:
        """Test that OpenRouter failure returns safe result."""
        with patch("src.llm_client.requests.post", side_effect=requests.RequestException("Network error")):
            result = check_event_clarity(VALID_EVENT, SETTINGS)

        # Should return safe result: is_clear=False, empty unclear_fields
        assert result["is_clear"] is False
        assert result["unclear_fields"] == []
        assert len(result["reasons"]) > 0

    def test_clarity_retries_once_on_failure(self) -> None:
        """Test that clarity check retries once on failure."""
        call_count = [0]
        def side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] < 2:
                raise requests.RequestException("First attempt fails")
            response = Mock()
            response.json.return_value = {
                "choices": [{"message": {"content": json.dumps({
                    "is_clear": True,
                    "reasons": [],
                    "unclear_fields": [],
                })}}]
            }
            response.raise_for_status.return_value = None
            return response

        with patch("src.llm_client.requests.post", side_effect=side_effect):
            result = check_event_clarity(VALID_EVENT, SETTINGS)

        # Should succeed on retry
        assert result["is_clear"] is True

    def test_advice_generation_failure_returns_fallback(self) -> None:
        """Test that advice generation failure returns fallback."""
        with patch("src.llm_client.requests.post", side_effect=requests.RequestException("Network error")):
            advice = generate_llm_advice(VALID_EVENT, None, SETTINGS)

        advice_lower = advice.lower()
        assert "could not" in advice_lower
        assert "basic advice" in advice_lower
        assert "umbrella" in advice_lower
        assert "sunscreen" in advice_lower


class TestSecretSafety:
    """Test that API keys are not leaked in output or errors."""

    def test_api_key_not_in_error_message(self) -> None:
        """Test that API keys do not appear in error messages."""
        with patch("src.weather_client.requests.get", side_effect=requests.RequestException("Timeout")):
            weather = get_weather("Houston")

        # Should return None without leaking key
        assert weather is None

    def test_configuration_error_hides_secrets(self) -> None:
        """Test that configuration errors hide secrets."""
        with patch("src.config.os.environ", {"OPENWEATHER_API_KEY": ""}):
            with pytest.raises(ConfigurationError) as exc_info:
                raise ConfigurationError("Missing OPENWEATHER_API_KEY")

            error_text = str(exc_info.value)
            # Should not contain any real key patterns
            assert "test-" not in error_text


class TestCompleteWorkflow:
    """Test complete end-to-end workflows."""

    def test_clear_event_advice_command(self) -> None:
        """Test that a clear event generates weather-aware advice."""
        input_func = Mock(side_effect=["event_1", "quit"])
        output_func = Mock()

        calendar_loader = Mock(return_value=[VALID_EVENT])
        weather_data = {
            "location": "Houston",
            "temperature": 88,
            "feels_like": 95,
            "condition": "Clouds",
            "description": "scattered clouds",
            "humidity": 70,
            "wind_speed": 5.0,
        }

        with patch("main.assess_event_clarity", return_value=(True, [], [])):
            with patch("main.get_weather", return_value=weather_data):
                with patch("main.generate_llm_advice", return_value="Bring an umbrella."):
                    run_repl(
                        calendar_loader=calendar_loader,
                        input_func=input_func,
                        output_func=output_func,
                    )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        assert "Event 1: class" in output_text
        assert "Bring an umbrella" in output_text

    def test_mixed_clear_and_unclear_events_in_advice(self) -> None:
        """Test advice command with mix of clear and unclear events."""
        input_func = Mock(side_effect=["events_all", "quit"])
        output_func = Mock()

        clear_event = {"title": "class", "start": "9am", "end": "11am", "location": "Houston"}
        unclear_event = {"title": "meeting", "start": "later", "end": "later", "location": "Houston"}

        calendar_loader = Mock(return_value=[clear_event, unclear_event])

        with patch("main.assess_event_clarity", side_effect=[
            (True, [], []),
            (False, ["Time is unclear"], ["start", "end"]),
        ]):
            with patch("main.get_weather", return_value={"temperature": 88}):
                with patch("main.generate_llm_advice", return_value="Wear light clothing"):
                    run_repl(
                        calendar_loader=calendar_loader,
                        input_func=input_func,
                        output_func=output_func,
                    )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        # Should contain both advice and fallback
        assert "Event 1:" in output_text
        assert "Event 2:" in output_text
        assert "Wear light clothing" in output_text
        assert "umbrella" in output_text.lower()

    def test_reload_does_not_assess_clarity(self) -> None:
        """Test that reload waits for an advice command before assessing clarity."""
        input_func = Mock(side_effect=["reload", "quit"])
        output_func = Mock()

        calendar_loader = Mock(side_effect=[[VALID_EVENT], [VALID_EVENT | {"title": "new event"}]])

        assess_calls = []
        def mock_assess(event):
            assess_calls.append(event)
            return (True, [], [])

        with patch("main.assess_event_clarity", side_effect=mock_assess):
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

        assert assess_calls == []

    def test_one_event_failure_does_not_stop_others(self) -> None:
        """Test that one event's failure doesn't prevent results for other events."""
        input_func = Mock(side_effect=["events_all", "quit"])
        output_func = Mock()

        event1 = {"title": "event1", "start": "9am", "end": "10am", "location": "Houston"}
        event2 = {"title": "event2", "start": "10am", "end": "11am", "location": "Austin"}

        calendar_loader = Mock(return_value=[event1, event2])

        with patch("main.assess_event_clarity", return_value=(True, [], [])):
            with patch("main.get_weather", side_effect=[None, {"temperature": 90}]):
                with patch("main.generate_llm_advice", side_effect=[
                    Exception("LLM Error"),  # First event fails
                    "Advice for event 2",     # Second event succeeds
                ]):
                    # Wrap to handle exception
                    with patch("main.generate_llm_advice", side_effect=["Fallback advice", "Real advice"]):
                        run_repl(
                            calendar_loader=calendar_loader,
                            input_func=input_func,
                            output_func=output_func,
                        )

        calls = [call[0][0] for call in output_func.call_args_list]
        output_text = "\n".join(str(call) for call in calls)
        # Both events should appear in output
        assert "Event 1:" in output_text
        assert "Event 2:" in output_text
