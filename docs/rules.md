# Rules: AI Coding Guardrails

## 1. Project Scope

Build only the minimal CLI MVP.

Use:

* Python 3.12
* `requests`
* `python-dotenv`
* `pytest`
* OpenWeather API
* OpenRouter API with `google/gemini-3.5-flash`

Do not add:

* GUI
* web app
* database
* login/auth
* calendar sync
* complex scheduling
* ISO datetime requirements
* unnecessary architecture

Keep the project small and simple.

## 2. Event Input Rules

Each event in `calendar.json` must use exactly these text fields:

```json
{
  "title": "school",
  "start": "morning 9am",
  "end": "afternoon 1pm",
  "location": "Houston"
}
```

Rules:

* `title` must be non-empty.
* `start`, `end`, and `location` may be natural text.
* Do not require ISO datetime.
* Missing fields, wrong types, or empty title are invalid.
* Empty or vague `start`, `end`, or `location` becomes unclear when advice is requested.
* Never write corrections or clarity results back to `calendar.json`.

## 3. CLI Command Rules

The CLI must be quiet at startup.

Startup print a warm welcome message only. Do not print advice automatically.

Supported commands only:

```text
help
events_all
event_{number}
reload
exit
quit
```

Rules:

* `help` lists only supported commands.
* `events_all` generates advice for all events.
* `event_{number}` generates advice for one event, such as `event_1`.
* Event numbers are one-based.
* `reload` reloads `calendar.json` but does not print advice.
* `exit` and `quit` stop the app.
* Remove or reject old commands: `events`, `advice`, `today`, `event <number>`.

## 4. Advice Rules

Advice is generated only after:

```text
events_all
event_{number}
```

Rules:

* Generate advice one event at a time.
* Never combine multiple events into one LLM request.
* Label each result with event number and title.
* `events_all` returns one result per event in calendar order.
* `event_{number}` returns only one result.
* Failure for one event must not stop later events.

## 5. Clarity and Fallback Rules

Use OpenRouter for semantic clarity checks when advice is requested.

Rules:

* Do not replace LLM clarity checking with hard-coded vague-word matching.
* Validate the LLM response before using it.
* Retry a failed clarity request once.
* If clarity checking fails twice, report service unavailable.
* Do not invent unclear fields.
* Verify clear locations with OpenWeather.
* If time or location is unclear, do not ask follow-up questions.

Use exactly this fallback message for unclear events:

```text
Sorry, I still do not have enough clear time or location information. To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM.
```

The fallback applies only to that event.

## 6. LLM Rules

The LLM must not:

* invent events
* invent exact times
* invent weather
* use data not provided by the app

The LLM should:

* use only event and weather context
* say weather is unavailable if weather data is unavailable
* keep advice concise and practical

## 7. Weather Rules

Use OpenWeather for weather data.

Rules:

* Use the event `location` field.
* Current weather is acceptable for the MVP.
* Do not claim forecast data if only current weather was fetched.
* If weather lookup fails, continue gracefully.

## 8. Security Rules

Rules:

* API keys must come from environment variables.
* Never hard-code API keys.
* Never print full API keys.
* Never commit `.env`.
* Provide `.env.example`.
* Do not commit `.venv/`.

## 9. Testing Rules

Use `pytest`.

Rules:

* Mock OpenRouter and OpenWeather.
* Do not require real API calls in unit tests.
* Test startup.
* Test supported commands.
* Test old commands are rejected.
* Test unclear event fallback.
* Test one-event advice.
* Test all-event advice.
* Test mixed clear and unclear events.
* Test that `calendar.json` is not modified.