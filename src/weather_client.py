from typing import Any

import requests

from .config import ConfigurationError, load_settings


OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
REQUEST_TIMEOUT_SECONDS = 10


def get_weather(location: str) -> dict[str, Any] | None:
    """Fetch and normalize current weather for a non-empty location."""
    if not isinstance(location, str) or not location.strip():
        return None

    try:
        settings = load_settings()
    except ConfigurationError:
        return None

    try:
        response = requests.get(
            OPENWEATHER_URL,
            params={
                "q": location.strip(),
                "appid": settings.openweather_api_key,
                "units": "imperial",
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except Exception:
        return None

    try:
        payload = response.json()
    except (requests.JSONDecodeError, ValueError):
        return None

    return _normalize_weather(payload)


def _normalize_weather(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    try:
        location = payload["name"]
        temperature = payload["main"]["temp"]
        feels_like = payload["main"]["feels_like"]
        humidity = payload["main"]["humidity"]
        condition = payload["weather"][0]["main"]
        description = payload["weather"][0]["description"]
        wind_speed = payload["wind"]["speed"]
    except (KeyError, IndexError, TypeError):
        return None

    text_values = (location, condition, description)
    number_values = (temperature, feels_like, humidity, wind_speed)

    if any(not isinstance(value, str) or not value.strip() for value in text_values):
        return None

    if any(not _is_number(value) for value in number_values):
        return None

    return {
        "location": location,
        "temperature": temperature,
        "feels_like": feels_like,
        "condition": condition,
        "description": description,
        "humidity": humidity,
        "wind_speed": wind_speed,
        "source": "OpenWeather",
    }


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)
