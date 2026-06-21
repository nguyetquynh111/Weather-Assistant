import re
from collections.abc import Callable, Sequence
from pathlib import Path

from src.calendar_loader import load_calendar
from src.clarity import assess_event_clarity
from src.llm_client import generate_llm_advice
from src.weather_client import get_weather


Event = dict[str, str]
CalendarLoader = Callable[[str | Path], list[Event]]

HELP_TEXT = """Available commands:
  help             Show available commands
  events_all       Generate advice for all events
  event_{number}   Generate advice for event {number}
  reload           Reload calendar.json
  exit / quit      Exit the app"""

WELCOME_TEXT = (
    "Welcome to the Weather-Aware Personal Assistant! "
    "I loaded {event_count} event(s). Type help to see commands."
)

UNCLEAR_EVENT_FALLBACK = (
    "Sorry, I still do not have enough clear time or location information. "
    "To avoid wasting time, I recommend that you always carry an umbrella and apply sunscreen before 4 PM."
)


def run_advice_workflow(event: Event, is_resolved: bool, event_number: int) -> str:
    """Generate advice for a single event, or fallback if unresolved."""
    header = f"Event {event_number}: {event.get('title', 'Untitled')}"

    if not is_resolved:
        return f"{header}\n{UNCLEAR_EVENT_FALLBACK}"

    location = event.get("location", "").strip()
    weather = get_weather(location) if location else None

    advice = generate_llm_advice(event, weather)
    return f"{header}\n{advice}"


def format_events(events: Sequence[Event]) -> str:
    """Format loaded events for terminal display."""
    if not events:
        return "No events are loaded."

    return "\n".join(
        f"{number}. {event['title']} | {event['start']} to {event['end']} | "
        f"{event['location']}"
        for number, event in enumerate(events, start=1)
    )


def parse_event_number(command: str, event_count: int) -> int | str:
    """Return a zero-based event position or a displayable validation error."""
    match = re.fullmatch(r"event_(\d+)", command)

    if match is None:
        return "Usage: event_{number}"

    if event_count == 0:
        return "No events are loaded."

    event_number = int(match.group(1))

    if not 1 <= event_number <= event_count:
        return f"Event number must be between 1 and {event_count}."

    return event_number - 1


def _print_all_advice(
    events: Sequence[Event],
    output_func: Callable[[str], None],
) -> None:
    """Assess and print advice for all loaded events, one at a time."""
    if not events:
        output_func("No events are loaded.")
        return

    for idx, event in enumerate(events):
        is_resolved, _reasons, _unclear_fields = assess_event_clarity(event)
        advice = run_advice_workflow(event, is_resolved, idx + 1)
        output_func(advice)


def run_repl(
    calendar_path: str | Path = "calendar.json",
    *,
    calendar_loader: CalendarLoader = load_calendar,
    input_func: Callable[[str], str] = input,
    output_func: Callable[[str], None] = print,
) -> None:
    """Load the calendar and run the command-line REPL."""
    try:
        events = calendar_loader(calendar_path)
    except Exception:
        events = []
        output_func("Could not load the calendar.")

    output_func(WELCOME_TEXT.format(event_count=len(events)))

    while True:
        try:
            command = input_func("> ").strip()
        except (EOFError, KeyboardInterrupt):
            output_func("Goodbye.")
            return

        if not command:
            continue

        normalized_command = command.lower()

        if normalized_command == "help":
            output_func(HELP_TEXT)

        elif normalized_command == "events_all":
            _print_all_advice(events, output_func)

        elif normalized_command.startswith("event_"):
            selected_position = parse_event_number(normalized_command, len(events))

            if isinstance(selected_position, int):
                is_resolved, _reasons, _unclear_fields = assess_event_clarity(
                    events[selected_position]
                )
                advice = run_advice_workflow(
                    events[selected_position],
                    is_resolved,
                    selected_position + 1,
                )
                output_func(advice)
            else:
                output_func(selected_position)

        elif normalized_command == "reload":
            try:
                reloaded_events = calendar_loader(calendar_path)
            except Exception:
                output_func("Could not reload the calendar. Existing events were kept.")
            else:
                events = reloaded_events
                output_func(f"Reloaded {len(events)} event(s).")

        elif normalized_command in {"exit", "quit"}:
            output_func("Goodbye.")
            return

        else:
            output_func("Unknown command. Type 'help' for available commands.")


if __name__ == "__main__":
    run_repl()
