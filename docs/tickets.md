# Tickets: CLI Weather-Aware Personal Assistant

---

## Ticket 1: Implement the Python Environment

### Goal

Create one reproducible Python 3.12 development environment for the project.

### Tasks

- Create `requirements.txt` with `requests`, `python-dotenv`, and `pytest`.
- Create the project environment with `python -m venv .venv`.
- Install `requirements.txt` into `.venv`.
- Create or update `.gitignore` to exclude `.venv/`, `.env`, Python caches,
  pytest caches, and generated files.
- Add setup, activation, dependency installation, run, and test commands to
  `README.md`.

### Done When

- `.venv/bin/python` reports Python 3.12.
- `.venv/bin/python -m pip install -r requirements.txt` succeeds.
- `.venv/` and `.env` are ignored by Git.
- A developer can recreate and activate the environment using `README.md`.

---

## Ticket 2: Implement Application Configuration

### Goal

Expose safe, validated application settings from the preloaded process
environment.

### Tasks

- Create `config.py`.
- Read `OPENWEATHER_API_KEY`, `OPENROUTER_API_KEY`, and `OPENROUTER_MODEL` from
  the process environment.
- Validate required settings and the required OpenRouter model.
- Return clear configuration errors without including secret values.
- Create `.env.example` with variable names and safe placeholder values.
- Add configuration tests, including missing variables and secret-safe errors.

### Done When

- Valid settings are available to both API clients.
- Missing or invalid settings produce actionable errors.
- No project module reads or reloads `.env`.
- Raw API keys never appear in output or exceptions.

---

## Ticket 3: Implement Calendar Loading and Validation

### Goal

Load valid schedule events from `calendar.json` without crashing on bad input.

### Tasks

- Create `calendar_loader.py`.
- Read the calendar path and parse JSON.
- Validate the top-level value and every event using the schema in `specs.md`.
- Skip invalid events with a useful warning while preserving valid events.
- Return clear errors for a missing file or malformed JSON.
- Add unit tests for valid, mixed, missing, malformed, and wrong-shape input.

### Done When

- Valid events are returned in file order.
- Invalid events are skipped and explained.
- Missing and malformed calendar files do not crash the app.
- Tests cover the calendar acceptance criteria in `specs.md`.

---

## Ticket 4: Implement the OpenRouter API Call

### Goal

Create the shared HTTP transport used for all OpenRouter requests.

### Tasks

- Create `llm_client.py`.
- Implement the OpenRouter chat-completions POST request defined in `tech.md`.
- Read the API key and model through `config.py`.
- Support both structured clarity responses and text advice responses.
- Apply a finite timeout and validate the HTTP and completion response shape.
- Convert missing configuration, timeout, network, HTTP, and malformed response
  failures into safe application-level errors.
- Add unit tests with mocked HTTP responses; do not make real API calls.

### Done When

- The client sends the documented endpoint, headers, model, messages, and response
  format.
- Successful calls return the assistant message content.
- Every expected failure is handled without leaking secrets or crashing.
- Clarity and advice can reuse the same request transport.

---

## Ticket 5: Implement the OpenWeather API Call

### Goal

Fetch and normalize current weather for an event location.

### Tasks

- Create `weather_client.py` with `get_weather(location)`.
- Call the OpenWeather current-weather endpoint using the location text.
- Read the API key through `config.py` and use a finite timeout.
- Validate the location before sending the request.
- Normalize successful responses to the weather schema in `specs.md`.
- Return `None` for missing configuration, timeout, network, HTTP, city-not-found,
  or malformed response failures.
- Add unit tests with mocked HTTP responses; do not make real API calls.

### Done When

- A valid response becomes the documented normalized weather object.
- Failed lookups return `None` and do not invent weather.
- The API key is not printed or included in errors.

---

## Ticket 6: Implement the CLI REPL

### Goal

Expose the assistant through the required terminal commands and establish the
command-routing boundaries used by the advice workflow.

### Tasks

- Create `main.py` and start the REPL with events loaded from `calendar.json`.
- Implement `help`, `events`, `advice`, `event <number>`, `reload`, `exit`, and
  `quit`.
- Route `event <number>` once and `advice` once per loaded event through a
  single-event product-workflow boundary that later tickets can complete.
- Handle empty input, unknown commands, invalid event numbers, and reload errors.
- Keep command parsing and display separate from product logic.
- Add command-routing tests with workflow and user-input boundaries mocked.

### Done When

- Every command is recognized as defined in `specs.md`.
- `event <number>` routes only its selected event; `advice` routes every loaded
  event separately in calendar order.
- Invalid commands and event numbers do not crash the REPL.

---

## Ticket 7: Implement LLM Event Clarity and Unclear-Event Fallback

### Goal

Use OpenRouter and OpenWeather to assess event clarity and immediately give
universal fallback advice when time or location is unclear.

### Tasks

- Create `clarity.py` with `is_event_clear(event)` and
  `assess_event_clarity(event)`.
- Implement `check_event_clarity(event)` in `llm_client.py` using the shared
  OpenRouter transport.
- Build the clarity prompt and structured response format defined by `tech.md`.
- Validate the decoded `is_clear`, `reasons`, and `unclear_fields` fields before
  using them.
- Retry request, JSON, and schema failures once; after two failures, return a safe
  unavailable result with no invented unclear fields.
- Do not add a hard-coded vague-word matcher.
- Check every valid event for clarity after startup loading and after `reload`,
  before accepting commands.
- Verify every semantically clear location with OpenWeather; a failed lookup makes
  `location` unclear.
- If time or location is unclear, do not prompt for corrections; immediately show
  the exact umbrella and sunscreen fallback from `specs.md`.
- Mark unclear events unresolved for the loaded session and leave `calendar.json`
  unchanged.
- Keep each event's in-memory review result so advice commands show the same
  fallback without another clarity check or question.
- Scope the fallback to its event so one unresolved event does not affect the
  review status or later advice of other events.
- Add tests for clear, unclear, malformed, and failed LLM responses, proactive
  startup and reload review, immediate fallback behavior, OpenWeather validation,
  unchanged calendar data, and unresolved advice commands.

### Done When

- Clear events proceed without a question and return `True, []` from the clarity
  check.
- Unclear events immediately print the exact fallback without asking the user for
  time or location corrections.
- Invalid or unavailable clarity output is retried once and then produces a safe
  service-unavailable result.
- Clarity service failure is reported separately and never prompts corrections
  for otherwise valid fields.
- Unclear-event review and advice leave `calendar.json` unchanged.
- Advice for an unresolved event reuses the exact fallback without another check
  or question.
- Multiple unresolved events are tracked independently and each fallback is
  labeled with its event number and title.
- Tests mock OpenRouter and cover the clarity and fallback acceptance criteria in
  `specs.md`.

---

## Ticket 8: Implement LLM Advice Generation

### Goal

Generate concise weather-aware advice from an event and normalized weather.

### Tasks

- Create `advice.py`.
- Implement `generate_llm_advice(event, weather)` in `llm_client.py` using the
  shared OpenRouter transport.
- Build the system and user prompts defined in `tech.md`.
- Require the output sections defined in `specs.md`.
- Clearly represent unavailable weather and never invent conditions.
- Return the specified non-LLM fallback when advice generation fails.
- Connect the REPL advice commands to weather lookup and advice generation using
  the clarity result recorded during startup or reload review.
- Generate advice through the product workflow one event at a time. Do not combine
  multiple events into one LLM prompt.
- Make `event <number>` print exactly one labeled result for the selected event.
- Make `advice` print one labeled result per loaded event in calendar order and
  continue when an individual event uses a fallback or fails.
- Add tests for prompt content, successful output, unavailable weather, malformed
  output, OpenRouter failure, one-event output, mixed multi-event daily output,
  continuation after individual failure, and end-to-end workflow routing.

### Done When

- The prompt contains only the supplied event and weather context.
- Successful output contains all required sections.
- Missing weather and LLM failures produce the specified safe behavior.
- `event <number>` returns one labeled advice block for only that event.
- `advice` returns one labeled advice block for every loaded event, including a
  mix of weather-aware results and event-specific fallbacks.
- One event's fallback or failure does not prevent later event results.

---

## Ticket 9: Complete Integration Tests and Demo Setup

### Goal

Make the MVP reproducible, testable, and ready for a terminal demo.

### Tasks

- Finish `README.md` configuration, run, command, and test documentation.
- Add integration tests for the success and fallback flows in `specs.md`.
- Verify missing calendar, invalid event, unclear-event fallback, unverifiable
  location, weather failure, OpenRouter failure, and secret-safety behavior.
- Run the full test suite inside `.venv`.

### Done When

- `.venv/bin/python main.py` starts the assistant.
- `.venv/bin/python -m pytest` passes without real API calls.
- The project satisfies `PRD.md`, `specs.md`, `tech.md`, and `rules.md`.
- The README is sufficient for another developer to run the demo.

---

## Ticket 10: Replace Advice Commands and Make Startup Quiet

### Goal

Update the current CLI so it no longer prints a long advice dump when the app opens and only generates advice through the new required commands.

### Tasks

- Remove automatic all-event advice generation from startup.
- Remove automatic all-event advice generation from `reload`.
- Make startup load `calendar.json`, show a short ready message or prompt, and wait for user input.
- Replace old command routing with exactly: `help`, `events_all`, `event_{number}`, `reload`, `exit`, and `quit`.
- Make `help` list only the commands above.
- Implement `events_all` as the command that prints advice for all loaded events in calendar order.
- Implement `event_{number}` using underscore syntax, such as `event_1`, to print advice for exactly one selected event.
- Reject old or extra commands such as `events`, `advice`, `today`, and `event <number>` as unknown commands.
- Keep advice generation one event at a time; do not combine multiple events into one LLM prompt.
- Keep the existing unclear-event fallback and API-failure behavior, but trigger it only when advice is requested.

### Done When

- Opening the CLI does not print advice for every event.
- `reload` does not print advice for every event.
- `help` shows only `help`, `events_all`, `event_{number}`, `reload`, `exit`, and `quit`.
- `events_all` prints one labeled advice block per loaded event.
- `event_1` prints exactly one labeled advice block for event 1.
- `event 1`, `events`, `advice`, and `today` are handled as unknown commands.

---

## Ticket 11: Update Tests and for the New Command Interface

### Goal

Add regression coverage for the quiet CLI startup and new command names.

### Tasks

- Update CLI command tests to use `events_all` and `event_{number}`.
- Add a test proving startup loads events but does not call the all-event advice workflow.
- Add a test proving `reload` reloads the calendar but does not call the all-event advice workflow.
- Add tests for valid single-event commands such as `event_1` and `event_2`.
- Add tests for invalid single-event commands such as `event_0`, `event_x`, `event_`, `event 1`, and out-of-range event numbers.
- Add tests that removed commands `events`, `advice`, and `today` are not listed in `help` and are treated as unknown commands.
- Add or update integration tests for `events_all`, mixed clear/unclear events, and continuation after one event failure.
- Update README instructions to show `events_all` and `event_1` only.
- Run the full test suite inside `.venv`.

### Done When

- Tests fail if startup prints all advice automatically.
- Tests fail if `reload` prints all advice automatically.
- Tests pass for `events_all` and `event_{number}`.
- Tests reject removed commands and old `event <number>` syntax.
- README instructions match the implemented CLI behavior.
- `.venv/bin/python -m pytest` passes without real API calls.

