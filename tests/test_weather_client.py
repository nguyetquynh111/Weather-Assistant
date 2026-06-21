from unittest.mock import Mock, patch

import requests

from src.config import REQUIRED_OPENROUTER_MODEL, Settings
from src.weather_client import OPENWEATHER_URL, REQUEST_TIMEOUT_SECONDS, get_weather


SETTINGS = Settings(
    openweather_api_key="weather-secret",
    openrouter_api_key="router-secret",
    openrouter_model=REQUIRED_OPENROUTER_MODEL,
)
VALID_RESPONSE = {
    "name": "Houston",
    "main": {"temp": 92, "feels_like": 99, "humidity": 70},
    "weather": [{"main": "Clouds", "description": "scattered clouds"}],
    "wind": {"speed": 8.5},
}


def test_get_weather_returns_normalized_weather() -> None:
    response = Mock()
    response.json.return_value = VALID_RESPONSE

    with (
        patch("src.weather_client.load_settings", return_value=SETTINGS),
        patch("src.weather_client.requests.get", return_value=response) as get,
    ):
        weather = get_weather(" Houston ")

    assert weather == {
        "location": "Houston",
        "temperature": 92,
        "feels_like": 99,
        "condition": "Clouds",
        "description": "scattered clouds",
        "humidity": 70,
        "wind_speed": 8.5,
        "source": "OpenWeather",
    }
    get.assert_called_once_with(
        OPENWEATHER_URL,
        params={
            "q": "Houston",
            "appid": "weather-secret",
            "units": "imperial",
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )


def test_get_weather_rejects_empty_location_without_request() -> None:
    with patch("src.weather_client.requests.get") as get:
        assert get_weather("   ") is None

    get.assert_not_called()


def test_get_weather_returns_none_for_timeout_without_leaking_secret(capsys) -> None:
    with (
        patch("src.weather_client.load_settings", return_value=SETTINGS),
        patch(
            "src.weather_client.requests.get",
            side_effect=requests.Timeout("weather-secret"),
        ),
    ):
        assert get_weather("Houston") is None

    captured = capsys.readouterr()
    assert "weather-secret" not in captured.out + captured.err


def test_get_weather_returns_none_for_malformed_response() -> None:
    response = Mock()
    response.json.return_value = {"name": "Houston", "main": {}}

    with (
        patch("src.weather_client.load_settings", return_value=SETTINGS),
        patch("src.weather_client.requests.get", return_value=response),
    ):
        assert get_weather("Houston") is None
