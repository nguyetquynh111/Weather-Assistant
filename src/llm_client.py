import json
from typing import Any

import requests

from .advice import ADVICE_FALLBACK, build_advice_prompt
from .config import ConfigurationError, Settings, load_settings


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
REQUEST_TIMEOUT_SECONDS = 15
MAX_COMPLETION_TOKENS = 800


class LLMClientError(RuntimeError):
    """Raised when an OpenRouter request cannot return usable content."""


def request_chat_completion(
    messages: list[dict[str, str]],
    response_format: dict[str, Any],
    settings: Settings | None = None,
) -> str:
    """Send a chat-completions request and return assistant message content."""
    try:
        active_settings = settings if settings is not None else load_settings()
    except ConfigurationError as error:
        raise LLMClientError(f"OpenRouter configuration error: {error}") from None

    headers = {
        "Authorization": f"Bearer {active_settings.openrouter_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": active_settings.openrouter_model,
        "messages": messages,
        "response_format": response_format,
        "max_tokens": MAX_COMPLETION_TOKENS,
    }

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=body,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.Timeout:
        raise LLMClientError("OpenRouter request timed out.") from None
    except requests.RequestException:
        raise LLMClientError("OpenRouter request failed due to a network error.") from None

    try:
        response.raise_for_status()
    except requests.HTTPError:
        raise LLMClientError("OpenRouter returned an unsuccessful HTTP response.") from None

    try:
        payload = response.json()
    except (requests.JSONDecodeError, ValueError):
        raise LLMClientError("OpenRouter returned a malformed response.") from None

    content = _extract_message_content(payload)
    if content is None:
        raise LLMClientError("OpenRouter returned a malformed response.")

    return content


def _extract_message_content(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None

    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None

    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        return None

    message = first_choice.get("message")
    if not isinstance(message, dict):
        return None

    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        return None

    return content


def check_event_clarity(event: dict, settings: Settings | None = None) -> dict:
    """
    Assess whether an event has clear time and location information.

    Returns a dict with:
    - is_clear: bool indicating whether the event is clear
    - reasons: list of strings explaining why the event is unclear (empty if clear)
    - unclear_fields: list of field names that are unclear (start, end, location)

    If the LLM request fails, returns a safe unavailable result with empty unclear_fields.
    Retries once on network or parsing failures.
    """
    # Compact prompt: gemini-3.5-flash spends most of max_tokens on internal
    # reasoning; verbose prompts truncate JSON before it can be parsed.
    system_prompt = (
        "You assess calendar events for weather advice. "
        "Natural-language times like 'Monday 7:30am' or 'morning 9am' are clear enough. "
        "Only mark unclear when start, end, or location is missing, empty, or too vague "
        "(e.g. 'later', 'sometime', 'there'). "
        "Do not invent missing details. "
        "Return ONLY compact JSON with keys is_clear (bool), reasons (list), "
        "and unclear_fields (list). unclear_fields may only contain start, end, or location."
    )

    user_prompt = (
        f"title={event.get('title', '')}|"
        f"start={event.get('start', '')}|"
        f"end={event.get('end', '')}|"
        f"location={event.get('location', '')}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    response_format = {"type": "json_object"}

    # Try to get clarity, retry once on failure
    for attempt in range(2):
        try:
            content = request_chat_completion(messages, response_format, settings)
            result = _validate_clarity_response(json.loads(content))
            if result is not None:
                return result
        except (LLMClientError, json.JSONDecodeError, ValueError):
            if attempt == 0:
                continue  # Retry once
            break

    # Return safe unavailable result
    return {
        "is_clear": False,
        "reasons": ["Unable to verify event clarity; treating as potentially unclear."],
        "unclear_fields": [],
    }


def _validate_clarity_response(payload: Any) -> dict | None:
    """
    Validate and extract clarity response from LLM JSON.

    Returns a valid clarity dict or None if validation fails.
    """
    if not isinstance(payload, dict):
        return None

    is_clear = payload.get("is_clear")
    if not isinstance(is_clear, bool):
        return None

    reasons = payload.get("reasons")
    if not isinstance(reasons, list) or not all(isinstance(r, str) for r in reasons):
        return None

    unclear_fields = payload.get("unclear_fields")
    if not isinstance(unclear_fields, list):
        return None

    # Validate that unclear_fields only contains valid field names
    valid_fields = {"start", "end", "location"}
    if not all(f in valid_fields for f in unclear_fields):
        return None

    return {
        "is_clear": is_clear,
        "reasons": reasons,
        "unclear_fields": unclear_fields,
    }


def generate_llm_advice(event: dict, weather: dict[str, Any] | None, settings: Settings | None = None) -> str:
    """
    Generate weather-aware advice for an event.

    Returns a string with advice including Summary, Weather Impact, Preparation Advice, and Caveat sections.
    If advice generation fails, returns a safe non-LLM fallback.
    """
    system_prompt, user_prompt = build_advice_prompt(event, weather)

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    response_format = {"type": "text"}

    try:
        advice = request_chat_completion(messages, response_format, settings)
        return advice
    except LLMClientError:
        # Return safe non-LLM fallback
        return ADVICE_FALLBACK
