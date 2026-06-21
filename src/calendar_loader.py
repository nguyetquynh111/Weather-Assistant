import json
from collections.abc import Mapping
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


EVENT_FIELDS = ("title", "start", "end", "location")
EDITABLE_EVENT_FIELDS = frozenset(("start", "end", "location"))
Event = dict[str, str]
IndexedEvent = tuple[int, Event]


def load_calendar(path: str | Path = "calendar.json") -> list[Event]:
    """Load valid calendar events and silently skip invalid input."""
    return [event for _, event in load_calendar_with_indices(path)]


def load_calendar_with_indices(
    path: str | Path = "calendar.json",
) -> list[IndexedEvent]:
    """Load valid events together with their zero-based source array indices."""
    calendar_path = Path(path)

    try:
        with calendar_path.open(encoding="utf-8") as calendar_file:
            calendar_data = json.load(calendar_file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

    if not isinstance(calendar_data, list):
        return []

    valid_events: list[IndexedEvent] = []
    for source_index, event in enumerate(calendar_data):
        validation_error = _event_validation_error(event)
        if validation_error:
            continue

        valid_events.append(
            (
                source_index,
                {field: event[field] for field in EVENT_FIELDS},
            )
        )

    return valid_events


def update_event_location(
    calendar_path: str | Path,
    event_index: int,
    location: str,
) -> bool:
    """Atomically update one event location by its zero-based source index."""
    return update_event_fields(calendar_path, event_index, {"location": location})


def update_event_fields(
    calendar_path: str | Path,
    event_index: int,
    updates: Mapping[str, str],
) -> bool:
    """Atomically update validated time/location fields at one source index."""
    if (
        not isinstance(event_index, int)
        or isinstance(event_index, bool)
        or event_index < 0
        or not isinstance(updates, Mapping)
        or not updates
        or not set(updates).issubset(EDITABLE_EVENT_FIELDS)
        or any(not isinstance(value, str) or not value.strip() for value in updates.values())
    ):
        return False

    path = Path(calendar_path)
    try:
        with path.open(encoding="utf-8") as calendar_file:
            calendar_data = json.load(calendar_file)
    except (OSError, json.JSONDecodeError):
        return False

    if (
        not isinstance(calendar_data, list)
        or event_index >= len(calendar_data)
        or any(_event_validation_error(event) for event in calendar_data)
    ):
        return False

    updated_calendar = [event.copy() for event in calendar_data]
    updated_calendar[event_index].update(
        {field: value.strip() for field, value in updates.items()}
    )

    temporary_path: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            json.dump(updated_calendar, temporary_file, indent=2)
            temporary_file.write("\n")
            temporary_path = Path(temporary_file.name)
        temporary_path.replace(path)
    except OSError:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
        return False

    return True


def _event_validation_error(event: Any) -> str | None:
    if not isinstance(event, dict):
        return "event must be a JSON object."

    event_fields = set(event)
    required_fields = set(EVENT_FIELDS)
    if event_fields != required_fields:
        missing = sorted(required_fields - event_fields)
        unexpected = sorted(event_fields - required_fields)
        details = []
        if missing:
            details.append(f"missing fields: {', '.join(missing)}")
        if unexpected:
            details.append(f"unexpected fields: {', '.join(unexpected)}")
        return "; ".join(details) + "."

    for field in EVENT_FIELDS:
        value = event[field]
        if not isinstance(value, str) or not value.strip():
            return f"field '{field}' must be a non-empty string."

    return None
