"""Advice prompt construction and formatting for the weather-aware assistant."""

from typing import Any


SYSTEM_PROMPT = (
    "You are a weather-aware personal assistant. "
    "Use only the event and weather data provided. "
    "Do not invent missing time, location, or weather facts. "
    "Give short, practical advice. "
    "If weather data is missing, say it is unavailable. "
    "Do not provide emergency or safety-critical guarantees."
)

ADVICE_SECTIONS = [
    "1. Summary",
    "2. Weather Impact",
    "3. Preparation Advice",
    "4. Caveat",
]

ADVICE_FALLBACK = (
    "I could not generate AI advice right now.\n"
    "Basic advice: check the weather manually, bring an umbrella, bring water if it is hot, "
    "and apply sunscreen before 4 PM if you go outside."
)


def build_advice_prompt(
    event: dict[str, Any],
    weather: dict[str, Any] | None,
) -> tuple[str, str]:
    """
    Build the system and user prompts for advice generation.

    Returns a tuple of (system_prompt, user_prompt).
    """
    weather_summary = format_weather_summary(weather)

    user_prompt = (
        f"Event:\n"
        f"- Title: {event.get('title', '')}\n"
        f"- Start: {event.get('start', '')}\n"
        f"- End: {event.get('end', '')}\n"
        f"- Location: {event.get('location', '')}\n\n"
        f"Weather:\n{weather_summary}\n\n"
        f"Return advice with these sections:\n"
        f"1. Summary\n"
        f"2. Weather Impact\n"
        f"3. Preparation Advice\n"
        f"4. Caveat"
    )

    return SYSTEM_PROMPT, user_prompt


def format_weather_summary(weather: dict[str, Any] | None) -> str:
    """Format weather data for inclusion in the advice prompt."""
    if weather is None:
        return "Weather data is unavailable."

    return (
        f"Location: {weather.get('location', 'Unknown')}\n"
        f"Temperature: {weather.get('temperature')}°F (feels like {weather.get('feels_like')}°F)\n"
        f"Condition: {weather.get('condition')} ({weather.get('description')})\n"
        f"Humidity: {weather.get('humidity')}%\n"
        f"Wind Speed: {weather.get('wind_speed')} mph"
    )
