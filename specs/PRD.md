# PRD: CLI Weather-Aware Personal Assistant

## 1. Product Goal

Build a minimal CLI-based personal assistant that reads simple schedule events from `calendar.json`, fetches weather for each event location, and gives practical preparation advice only when the user requests it through a command.

The goal is to demonstrate a small AI-native coding project that combines:

* local structured input
* public weather data
* LLM-based clarity detection using OpenRouter
* LLM-based advice synthesis using OpenRouter
* simple CLI interaction with clean, command-based output

The CLI should not automatically print advice for all events when it starts. It should load the calendar, print a warm welcome line then wait for user commands, and only generate advice when the user explicitly asks for it.

## 2. Target User

The target user is a student or a busy person who wants quick preparation advice before daily events.

## 3. MVP Scope

The MVP will support:

* CLI REPL interaction
* reading events from `calendar.json`
* simple text-based event fields
* weather lookup by location through OpenWeather
* LLM-based detection of unclear event time or location through OpenRouter
* advice generation through OpenRouter
* one command to generate advice for all events
* one command pattern to generate advice for a single event
* OpenWeather verification that a location can be used for weather lookup
* safe fallback advice when an event's time or location is unclear
* service-unavailable handling that does not incorrectly label valid fields as unclear


## 4. Input Format

The app reads a local `calendar.json` file.

Each event has four fields, all stored as text:

```json
[
  {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston"
  }
]
```

Required fields:

* `title`: non-empty text
* `start`: text; unclear or empty text uses the universal fallback when advice is requested
* `end`: text; unclear or empty text uses the universal fallback when advice is requested
* `location`: text; unclear, empty, or unverifiable text uses the universal fallback when advice is requested

The MVP does not require ISO datetime input. Natural text such as `morning 9am`, `afternoon 1pm`, or `tomorrow 2pm` is acceptable.

Event numbers are based on the order of events in `calendar.json`.

For example:

* the first event is `event_1`
* the second event is `event_2`
* the third event is `event_3`

## 5. Startup and Reload Behavior

When the user starts the CLI app, the app should:

1. load `calendar.json`
2. validate that the file can be read
3. validate that each event has the required fields
4. print a warm welcome line
5. wait for the user to enter a command

The app should not automatically generate weather advice after startup.

The app should not automatically print fallback advice for unclear events after startup.

When the user runs `reload`, the app should reload `calendar.json` and return to the command prompt. It should not automatically generate advice after reloading.

A short message such as `Calendar loaded. Type help to see commands.` is acceptable.

## 6. Unclear Event Behavior

The assistant should use the OpenRouter LLM to decide whether an event's time and location are semantically clear enough when advice is requested.

A clear location must also produce a successful OpenWeather location lookup.

If the event time or location is unclear, the assistant should tell the user that it does not have enough clear time or location information and immediately give the universal fallback advice.

The assistant must not ask the user to correct the event.

Examples of unclear input:

* `start`: `later`
* `end`: `sometime`
* `location`: `there`
* `location`: empty string

Universal fallback message:

> Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.

If one event is unclear, only that event receives the fallback message. Other events should still be processed normally.

If OpenRouter is unavailable, the assistant should retry once and then report that the advice service is unavailable. It should not ask the user to replace event fields.

If OpenWeather is unavailable, the assistant should report that the weather service is unavailable. It should not incorrectly label a valid location as unclear only because the weather service failed.

## 7. Core User Flow

1. User starts the CLI app.
2. App loads events from `calendar.json`.
3. App prints a warm welcome line.
4. App waits for a command.
5. User enters `help`, `events_all`, `event_1`, `event_2`, `reload`, `exit`, or `quit`.
6. If the user enters `events_all`, the app generates separate advice for every event.
7. If the user enters `event_{number}`, the app generates advice only for that selected event.
8. For each requested event, the app checks whether the time and location are clear.
9. For clear events, the app fetches weather from OpenWeather.
10. The app sends schedule and weather context to OpenRouter.
11. The app displays a separate, labeled advice result for each requested event.
12. For unclear events, the app displays the universal fallback message instead of asking follow-up questions.

## 8. Commands

Minimum REPL commands:

| Command          | Purpose                                                                 |
| ---------------- | ----------------------------------------------------------------------- |
| `help`           | Show available commands.                                                |
| `events_all`     | Generate separate advice for every event in `calendar.json`.            |
| `event_{number}` | Generate advice for one selected event, such as `event_1` or `event_2`. |
| `reload`         | Reload `calendar.json` without automatically generating advice.         |
| `exit` / `quit`  | End the app.                                                            |

Commands that are not part of the MVP should be removed from the CLI.

The app should not support these old commands:

* `events`
* `advice`
* `event <number>`

## 9. Output Behavior

The CLI output should be clean and command-based.

On startup, the app may print a short ready message, but it should not print advice for all events.

Example startup output:

```text
Calendar loaded. Type help to see commands.
> 
```

Example `help` output:

```text
Available commands:
  help           Show available commands
  events_all     Generate advice for all events
  event_{number} Generate advice for event {number}
  reload         Reload calendar.json
  exit/quit     Exit the app
```

Example `events_all` output:

```text
Event 1: school
Advice:
Bring an umbrella because rain is likely near your event time. It may also be sunny before 4 PM, so apply sunscreen before leaving.

Event 2: grocery
Advice:
The weather looks hot. Bring water, wear light clothing, and apply sunscreen before 4 PM.
```

Example `event_1` output:

```text
Event 1: school
Advice:
Bring an umbrella because rain is likely near your event time. It may also be sunny before 4 PM, so apply sunscreen before leaving.
```

Example unclear event output:

```text
Event 2: lunch
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

## 10. Success Criteria

The MVP is successful if:

* the app can load a valid `calendar.json`
* the app waits for user commands after startup
* the app does not automatically print all advice on startup
* the app does not automatically print all advice after `reload`
* the app supports `help`
* the app supports `events_all`
* the app supports `event_{number}` such as `event_1`
* the app supports `reload`
* the app supports `exit` and `quit`
* the app removes old commands that are no longer part of the MVP
* the app uses OpenRouter to detect unclear time or location text when advice is requested
* the app verifies clear locations through OpenWeather when advice is requested
* the app gives the universal fallback advice for unclear events
* the app never asks the user to correct unclear time or location fields
* the app does not modify `calendar.json`
* the app fetches weather for clear locations
* the app uses OpenRouter to generate concise advice
* `events_all` returns one separate advice result per event
* `event_{number}` returns advice only for the selected event
* one unclear event receives its fallback without preventing advice for the other events
* the app does not crash on invalid input
* API keys are not printed or committed

## 11. Non-Goals

This MVP will not support:

* GUI or web interface
* Google Calendar or Outlook integration
* user authentication
* calendar editing
* complex natural language scheduling
* perfect time-zone handling
* emergency weather alerts
* long-term background monitoring
* automatic advice generation on startup
* automatic advice generation after reload
