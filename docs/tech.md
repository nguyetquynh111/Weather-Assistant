# Tech: CLI Weather-Aware Personal Assistant

## 1. Module Responsibilities

| File | Responsibility |
| --- | --- |
| `main.py` | Loads events, starts the quiet CLI REPL, parses commands, and routes advice requests. |
| `calendar_loader.py` | Reads and validates `calendar.json`. |
| `clarity.py` | Builds the clarity prompt and validates the LLM's structured result. |
| `weather_client.py` | Calls OpenWeather and normalizes weather data. |
| `llm_client.py` | Calls OpenRouter for clarity and advice. |
| `advice.py` | Runs the single-event advice workflow and formats output blocks. |
| `config.py` | Exposes API keys and safe settings loaded at application startup. |

### Project environment

```text
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

All later development, run, and test commands use this same `.venv`. Add new dependencies to `requirements.txt` and install them into `.venv`; do not create ticket-specific environments. `.venv/` must not be committed.

The Python virtual environment `.venv` is separate from the `.env` file containing configuration values. `.env` is already loaded into the process environment before the application starts. Project code must not open, read, parse, or reload `.env`; modules use `config.py`, `os.environ`, or injected settings instead.

## 2. Data Model

Use a simple event dictionary.

```python
Event = {
    "title": str,
    "start": str,
    "end": str,
    "location": str,
}
```

Do not require ISO datetime.

Example:

```json
{
  "title": "school",
  "start": "morning 9am",
  "end": "afternoon 1pm",
  "location": "Houston"
}
```

## 3. REPL Design

The CLI must not print all advice at startup.

Startup flow in `main.py`:

1. Load `calendar.json`.
2. Skip invalid events with warnings.
3. Print a warm welcome message, such as `Weather-Aware Personal Assistant ready. Type help for commands.`
4. Start the input loop.
5. Do not call OpenRouter or OpenWeather for every event at startup.

Supported commands:

```text
help
events_all
event_{number}
reload
exit
quit
```

Command behavior:

- `help`: print `Commands: help, events_all, event_{number}, reload, exit, quit`.
- `events_all`: loop over all loaded events in calendar order and call the single-event advice workflow for each event.
- `event_{number}`: parse commands matching `^event_(\d+)$`, validate the one-based number, and call the single-event advice workflow for only that event.
- `reload`: reload `calendar.json`, clear in-memory event/advice state, print a short reload result, and return to the prompt without printing advice.
- `exit` / `quit`: stop the app.

Removed commands must not be routed:

```text
events
advice
event <number>
today
```

## 4. Single-Event Advice Workflow

Create one workflow boundary for advice, for example:

```python
def build_event_advice(event: dict, event_number: int) -> str:
    ...
```

Workflow steps:

1. Assess event clarity with OpenRouter through `clarity.py`.
2. If clarity service is unavailable after retry, return the service-unavailable message for that event.
3. If the LLM marks time or location unclear, return the universal fallback for that event.
4. If the LLM does not mark `location` unclear, call `get_weather(location)`.
5. If OpenWeather cannot verify the location, return the universal fallback for that event.
6. If the event is clear, call `generate_llm_advice(event, weather)`.
7. If advice generation fails, return the non-LLM advice fallback.
8. Format the result as one labeled block starting with `Event {number}: {title}`.

`events_all` calls this function once per event. `event_{number}` calls it exactly once.

## 5. Clarity Logic

Clarity is a semantic LLM decision made when advice is requested. `calendar_loader.py` validates field presence and types and requires a non-empty title, but allows empty time or location text to continue so the fallback can be applied by the advice workflow.

Create public functions:

```python
def is_event_clear(event: dict) -> tuple[bool, list[str]]:
    ...

def assess_event_clarity(event: dict) -> tuple[bool, list[str], list[str]]:
    ...
```

Return values:

- `True, []` if the event is clear enough.
- `False, reasons` if time or location is too vague.

`assess_event_clarity` also returns the model-identified `unclear_fields`. The CLI may add `location` to those fields when OpenWeather cannot return normalized weather for it. These fields are diagnostic only and must never trigger an input prompt.

The clarity prompt must ask the model to:

- judge only whether `start`, `end`, and `location` are usable for weather-aware advice
- accept natural text without requiring ISO datetimes
- avoid inventing missing details
- return JSON with `is_clear: bool`, `reasons: list[str]`, and `unclear_fields: list[str]` restricted to `start`, `end`, and `location`

Local code must verify that the model response has that exact shape. If the OpenRouter request fails, JSON cannot be parsed, or the response shape is invalid, retry once. After two failed attempts, return `False`, a safe diagnostic reason, and an empty `unclear_fields` list. The CLI treats that empty list as service unavailability rather than event ambiguity. Do not use a keyword matcher as the semantic fallback.

Fallback message:

```text
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

Service-unavailable message:

```text
I could not verify this event because the clarity service is unavailable. No calendar changes were saved.
```

## 6. Weather API Design

Function:

```python
def get_weather(location: str) -> dict | None:
    ...
```

For MVP:

- Use OpenWeather current weather endpoint.
- Use `location` as the query string.
- Return normalized weather.
- Return `None` if the API fails.

Normalized weather:

```python
{
    "location": "Houston",
    "temperature": 92,
    "feels_like": 99,
    "condition": "Clouds",
    "description": "scattered clouds",
    "humidity": 70,
    "wind_speed": 8.5,
    "source": "OpenWeather",
}
```

## 7. OpenRouter Design

Functions:

```python
def check_event_clarity(event: dict) -> dict:
    ...

def generate_llm_advice(event: dict, weather: dict | None) -> str:
    ...
```

Both functions should share the same OpenRouter request transport, timeout, model configuration, and error handling. Keep their prompts and response validation separate because clarity returns structured data while advice returns text.

Use:

- method and URL: `POST https://openrouter.ai/api/v1/chat/completions`
- authorization header: `Bearer <OPENROUTER_API_KEY>`
- content type: `application/json`
- model ID: `google/gemini-3.5-flash`
- request body: `model`, `messages`, a structured `response_format` for clarity, and a finite `max_tokens` cap
- response content: `choices[0].message.content`
- a finite HTTP timeout

Obtain the key and model setting from the preloaded process environment through `config.py`. The OpenRouter client must not open, read, parse, or reload `.env`. Validate the HTTP response and the model's structured clarity payload before returning it.

Environment variables:

```text
OPENWEATHER_API_KEY=
OPENROUTER_API_KEY=
OPENROUTER_MODEL=google/gemini-3.5-flash
```

Required model rule:

- Use `google/gemini-3.5-flash` for clarity checks and advice generation.
- Read the model setting from the loaded application configuration.

## 8. Prompt Template

System prompt:

```text
You are a weather-aware personal assistant.
Use only the event and weather data provided.
Do not invent missing time, location, or weather facts.
Give short, practical advice.
If weather data is missing, say it is unavailable.
Do not provide emergency or safety-critical guarantees.
```

User prompt:

```text
Event:
- Title: {title}
- Start: {start}
- End: {end}
- Location: {location}

Weather:
{weather_summary}

Return advice with these sections:
1. Summary
2. Weather Impact
3. Preparation Advice
4. Caveat
```

## 9. Error Handling

The app should not crash for common errors.

Handle:

- missing `calendar.json`
- invalid JSON
- missing fields
- unclear event data
- missing API keys
- weather API failure
- OpenRouter API failure
- clarity failure is not displayed as unclear event fields
- invalid command
- invalid `event_{number}` syntax or out-of-range number

## 10. Minimal Test Plan

Use `pytest`.

Test:

- valid calendar loading
- missing field detection
- startup with no advice generation
- `help` lists only current commands
- `events_all` returns one labeled result per event
- `event_1` returns exactly one labeled result
- `event 1`, `events`, `advice`, and `today` are unknown commands
- `reload` reloads calendar without printing all advice
- vague time detection
- vague location detection
- OpenWeather location verification
- fallback for unclear time or location without prompting
- one event failure does not stop later `events_all` results
- advice generation leaves `calendar.json` unchanged
- prompt contains event and weather data
- API key values are not printed
