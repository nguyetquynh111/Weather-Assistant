# Weather-Aware Personal Assistant

A Python 3.12 CLI assistant that reads `calendar.json`, fetches weather from OpenWeather, and uses an OpenRouter LLM to generate short weather-aware advice.

The CLI is intentionally quiet when it starts. It should load the calendar, show a small prompt/help hint, and wait for a command. 

## Development setup

From the project root, confirm that `python` is Python 3.12 and create one shared virtual environment:

```bash
python --version
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create local configuration from the safe example, then add your own API keys:

```bash
cp .env.example .env
```

Required values:

```text
OPENWEATHER_API_KEY=
OPENROUTER_API_KEY=
OPENROUTER_MODEL=google/gemini-3.5-flash
```

The application does not read `.env` itself. Load it into the current shell before running the CLI:

```bash
set -a
source .env
set +a
```

## Run the application

From the project root, run:

```bash
.venv/bin/python main.py
```

Startup behavior:

- Load valid events from `calendar.json`.
- Show a small ready message or prompt.
- Do not run all advice automatically.
- Do not run bulk clarity/weather review automatically.
- Wait for the user to enter a command.

## Commands

Only these commands are supported:

```text
help
events_all
event_{number}
reload
exit
quit
```

Command behavior:

- `help` — print the supported command list.
- `events_all` — print advice for all loaded events in calendar order.
- `event_{number}` — print advice for one event, using a one-based event number such as `event_1`, `event_2`, or `event_3`.
- `reload` — reload `calendar.json`, clear any in-memory event review/advice state, and return to the prompt without printing advice.
- `exit` / `quit` — stop the CLI.

## Advice behavior

Advice is generated only when the user runs `events_all` or `event_{number}`.

For each requested event, the app:

1. checks whether `start`, `end`, and `location` are clear enough for weather-aware advice;
2. verifies the location through OpenWeather;
3. fetches weather when possible;
4. sends the event and weather summary to OpenRouter;
5. prints one labeled advice block for that event.

Each event is processed independently. A fallback or API failure for one event must not stop advice for later events in `events_all`.

If time or location is unclear, the app does not modify `calendar.json`. It prints this fallback for that event only:

```text
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

If OpenRouter advice generation fails, show:

```text
I could not generate AI advice right now.
Basic advice: check the weather manually, bring an umbrella, bring water if it is hot, and apply sunscreen before 4 PM if you go outside.
```


## Sample Calendar

The app reads a local `calendar.json` list. Each event has exactly four text fields:

```json
[
  {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston"
  },
  {
    "title": "Vietnamese food",
    "start": "evening 6pm",
    "end": "evening 7pm",
    "location": "Bellaire"
  }
]
```

Field rules:

- `title`: non-empty string describing the event.
- `start`: natural language time text, such as `morning 9am`.
- `end`: natural language time text, such as `afternoon 1pm`.
- `location`: city or place text, such as `Houston` or `Bellaire`.

## Run the tests

Run the complete test suite without real API calls:

```bash
.venv/bin/python -m pytest
```
