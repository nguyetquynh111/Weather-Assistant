"""Event clarity assessment using LLM and weather verification."""

from .llm_client import check_event_clarity, LLMClientError
from .weather_client import get_weather


def assess_event_clarity(event: dict) -> tuple[bool, list[str], list[str]]:
    """
    Assess whether an event has clear time and location information.

    Returns a tuple of (is_clear, reasons, unclear_fields).
    - is_clear: True if event has clear time and location, False otherwise
    - reasons: List of strings explaining why event is unclear (empty if clear)
    - unclear_fields: List of field names that are unclear (start, end, location)

    If the LLM returns the event as clear, verifies the location with OpenWeather.
    A failed weather lookup adds 'location' to unclear_fields and reasons.
    """
    try:
        clarity_result = check_event_clarity(event)
    except LLMClientError as error:
        # LLM request failed; return safe unavailable result
        return (
            False,
            [f"Unable to assess event clarity: {error}"],
            [],
        )

    is_clear = clarity_result["is_clear"]
    reasons = clarity_result["reasons"]
    unclear_fields = clarity_result["unclear_fields"]

    # If LLM says it's clear, verify the location with OpenWeather
    if is_clear and "location" not in unclear_fields:
        location = event.get("location", "").strip()
        if location:
            weather = get_weather(location)
            if weather is None:
                # Location could not be verified
                is_clear = False
                unclear_fields = unclear_fields + ["location"]
                reasons = reasons + [f"Location '{location}' could not be verified."]

    return (is_clear, reasons, unclear_fields)


def is_event_clear(event: dict) -> tuple[bool, list[str]]:
    """
    Simple interface to check if an event is clear.

    Returns a tuple of (is_clear, reasons).
    - is_clear: True if event is clear, False otherwise
    - reasons: List of strings explaining why event is unclear (empty if clear)

    This is a convenience wrapper around assess_event_clarity that discards unclear_fields.
    """
    is_clear, reasons, _ = assess_event_clarity(event)
    return (is_clear, reasons)
