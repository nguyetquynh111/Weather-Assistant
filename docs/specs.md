# Specs: CLI Weather-Aware Personal Assistant

## 1. Event Input Spec

The app reads events from `calendar.json`.

Each event must be a JSON object with exactly these text fields:

```json
{
  "title": "school",
  "start": "morning 9am",
  "end": "afternoon 1pm",
  "location": "Houston"
}
```

### Required fields

| Field | Type | Rule |
| --- | --- | --- |
| `title` | string | Must not be empty. |
| `start` | string | Natural text is allowed. Empty or unclear text uses the universal fallback when advice is requested. |
| `end` | string | Natural text is allowed. Empty or unclear text uses the universal fallback when advice is requested. |
| `location` | string | City-style text is preferred. Empty, unclear, or unverifiable text uses the universal fallback when advice is requested. |

Do not require ISO datetime input.

## 2. Calendar Loading Behavior

When the app starts:

1. Try to read `calendar.json` from the project root.
2. If the file is missing, show a clear error and an example schema.
3. If JSON is invalid, show a clear parse error.
4. Validate that the top-level JSON value is a list of events.
5. Validate each event against the Event Input Spec above before using it.
6. If one event is invalid, show a warning, skip that event, and continue loading valid events.
7. Start the REPL prompt after loading. Do not generate advice, call OpenRouter, or call OpenWeather for every event at startup.

When the user runs `reload`:

1. Re-read `calendar.json`.
2. Replace the loaded event list.
3. Clear in-memory event review/advice state.
4. Show a short reload result such as `Calendar reloaded. 6 events loaded.`
5. Do not print all advice and do not bulk-review every event automatically.

## 3. Command Spec

Only these commands are supported:

```text
help
events_all
event_{number}
reload
exit
quit
```

### `help`

Print the supported command list only:

```text
Commands: help, events_all, event_{number}, reload, exit, quit
```

Do not list removed commands.

### `events_all`

Generate and print advice for all loaded valid events in calendar order.

Rules:

- Process one event at a time.
- Label each block with `Event {number}: {title}`.
- Continue after an individual event fallback or failure.
- Do not combine multiple events into one LLM advice request.

### `event_{number}`

Generate and print advice for exactly one event.

Rules:

- Use underscore syntax, for example `event_1`, `event_2`, `event_3`.
- Event numbers are one-based and match the loaded calendar order after invalid events are skipped.
- `event_0`, negative numbers, missing numbers, non-numeric numbers, and out-of-range numbers are invalid.
- `event 1` with a space is not supported.
- The command must not generate advice for any other event.

### `reload`

Reload `calendar.json`, clear in-memory state, and return to the prompt without printing advice.

### `exit` / `quit`

Stop the CLI.

### Removed commands

These commands are not part of the product anymore:

```text
events
advice
event <number>
today
```

They must not appear in `help` and should be handled as unknown commands.

## 4. Clarity Check Spec

Clarity is checked only for the event or events requested by `event_{number}` or `events_all`.

The app uses the OpenRouter LLM to check whether an event has enough time and location information. Local code validates the event schema, but it must not replace the LLM assessment with a hard-coded list of vague words.

The clarity request sends only the event's `title`, `start`, `end`, and `location` fields. The model must return structured data with this shape:

```json
{
  "is_clear": false,
  "reasons": ["The start time 'later' is not specific enough."],
  "unclear_fields": ["start"]
}
```

`is_clear` must be a boolean, `reasons` must be a list of strings, and `unclear_fields` must be a unique list containing only `start`, `end`, or `location`. A clear event returns `true` with empty `reasons` and `unclear_fields`. An unclear event returns non-empty lists for both. The app validates this response before using it.

If the LLM does not identify `location` as unclear, the app calls OpenWeather with that location. The location is clear only when OpenWeather returns normalized weather. A failed lookup adds `location` to `unclear_fields` with a reason that it could not be verified.

If OpenRouter fails or returns an invalid clarity response, the app retries once. If the retry also fails, it reports service unavailability for that event and does not invent unclear fields.

## 5. Unclear Event Fallback Spec

If time or location is unclear when advice is requested, the app must not ask the user for a correction, must not modify `calendar.json`, and must print the event number and title followed by:

```text
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

The fallback applies only to that event. It must not replace or suppress advice for other events in `events_all`.

## 6. Weather Lookup Spec

For the MVP:

- Use OpenWeather for weather lookup.
- Use the event `location` field.
- Fetch current weather or the simplest available forecast.
- Do not require exact datetime matching.
- If the weather API fails, do not invent weather.

Example normalized weather object:

```json
{
  "location": "Houston",
  "temperature": 92,
  "feels_like": 99,
  "condition": "Clouds",
  "description": "scattered clouds",
  "humidity": 70,
  "wind_speed": 8.5,
  "source": "OpenWeather"
}
```

## 7. Advice Generation Spec

The app sends the LLM:

- event title
- start text
- end text
- location text
- normalized weather data or an unavailable-weather note

The LLM should return concise advice with these sections:

```text
Summary:

Weather Impact:

Preparation Advice:

Caveat:
```

Advice is generated and displayed independently for each event:

- `event_{number}` returns one labeled advice block for only that event.
- `events_all` processes every loaded event in calendar order and returns one labeled advice block per event.
- Each block starts with the event number and title.
- A clear event receives its own weather-aware LLM advice.
- An unclear event receives the universal umbrella and sunscreen fallback in its own block.
- Failure or fallback for one event must not stop advice generation for remaining events.

Example `events_all` output shape:

```text
Event 1: school
Summary:
...

Weather Impact:
...

Preparation Advice:
...

Caveat:
...

Event 2: meeting
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

## 8. Fallback Behavior

### If weather fails after the event is otherwise clear

Show event details and say weather is unavailable. Do not invent weather details.

### If the OpenRouter clarity check fails

Retry once. If the retry fails, show:

```text
I could not verify this event because the clarity service is unavailable. No calendar changes were saved.
```

### If OpenRouter advice generation fails

Show:

```text
I could not generate AI advice right now.
Basic advice: check the weather manually, bring an umbrella, bring water if it is hot, and apply sunscreen before 4 PM if you go outside.
```

### If time or location is unclear

Show the required fallback:

```text
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

## 9. Acceptance Criteria

### AC1: Startup

Given a valid `calendar.json`, when the app starts, then the app loads events and shows the warm welcome prompt without printing advice for all events.

### AC2: Missing calendar

Given `calendar.json` is missing, when the app starts, then the app shows a clear error and example schema.

### AC3: Help command

Given the app is running, when the user runs `help`, then the app lists exactly `help`, `events_all`, `event_{number}`, `reload`, `exit`, and `quit`.

### AC4: Single-event advice

Given multiple events are loaded, when the user runs `event_1`, then the app checks and generates advice only for event 1 and displays exactly one labeled advice block.

### AC5: All-event advice

Given multiple events are loaded, when the user runs `events_all`, then the app emits one labeled advice block per event in calendar order. Clear events receive weather-aware advice, unclear events receive only their own fallback, and one event's failure does not stop the remaining results.

### AC6: Removed command handling

Given the user runs `events`, `advice`, `today`, or `event 1`, then the app treats the input as an unknown command and does not route it to advice generation.

### AC7: Unclear input fallback

Given clarity or OpenWeather marks fields as unclear during `event_{number}` or `events_all`, then the app leaves `calendar.json` unchanged and shows the umbrella and sunscreen fallback without asking for corrections.

### AC8: Reload is quiet

Given the user runs `reload`, then the app reloads the calendar and returns to the prompt without printing all advice.

### AC9: Secret safety

Given API keys exist, when the app runs, then it must not print the raw API keys.
