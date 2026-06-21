import json
from pathlib import Path
from typing import Any

from src.calendar_loader import (
    load_calendar,
    load_calendar_with_indices,
    update_event_fields,
    update_event_location,
)


VALID_EVENT = {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston",
}


def write_calendar(tmp_path: Path, data: Any) -> Path:
    calendar_path = tmp_path / "calendar.json"
    calendar_path.write_text(json.dumps(data), encoding="utf-8")
    return calendar_path


def test_load_calendar_returns_valid_events_in_file_order(tmp_path) -> None:
    second_event = VALID_EVENT | {"title": "meeting", "location": "Austin"}
    calendar_path = write_calendar(tmp_path, [VALID_EVENT, second_event])

    assert load_calendar(calendar_path) == [VALID_EVENT, second_event]


def test_load_calendar_skips_invalid_event(tmp_path) -> None:
    invalid_event = VALID_EVENT | {"location": ""}
    calendar_path = write_calendar(tmp_path, [VALID_EVENT, invalid_event])

    events = load_calendar(calendar_path)

    assert events == [VALID_EVENT]


def test_load_calendar_with_indices_preserves_source_positions(tmp_path) -> None:
    invalid_event = VALID_EVENT | {"location": ""}
    second_event = VALID_EVENT | {"title": "meeting", "location": "Austin"}
    calendar_path = write_calendar(tmp_path, [invalid_event, second_event])

    events = load_calendar_with_indices(calendar_path)

    assert events == [(1, second_event)]


def test_load_calendar_handles_missing_file(tmp_path) -> None:
    assert load_calendar(tmp_path / "missing.json") == []


def test_load_calendar_handles_malformed_json(tmp_path) -> None:
    calendar_path = tmp_path / "calendar.json"
    calendar_path.write_text("[{", encoding="utf-8")

    assert load_calendar(calendar_path) == []


def test_load_calendar_rejects_wrong_top_level_shape(tmp_path) -> None:
    calendar_path = write_calendar(tmp_path, VALID_EVENT)

    assert load_calendar(calendar_path) == []


def test_update_event_location_changes_only_selected_source_event(tmp_path) -> None:
    first_event = VALID_EVENT | {"location": "Houston"}
    second_event = VALID_EVENT | {"location": "there"}
    calendar_path = write_calendar(tmp_path, [first_event, second_event])

    assert update_event_location(calendar_path, 1, "Austin") is True

    saved_events = json.loads(calendar_path.read_text(encoding="utf-8"))
    assert saved_events == [first_event, second_event | {"location": "Austin"}]


def test_update_event_location_leaves_file_unchanged_for_invalid_index(
    tmp_path,
) -> None:
    calendar_path = write_calendar(tmp_path, [VALID_EVENT])
    original_content = calendar_path.read_text(encoding="utf-8")

    assert update_event_location(calendar_path, 3, "Austin") is False
    assert calendar_path.read_text(encoding="utf-8") == original_content


def test_update_event_fields_changes_only_selected_corrected_fields(tmp_path) -> None:
    second_event = VALID_EVENT | {"start": "later", "end": "sometime"}
    calendar_path = write_calendar(tmp_path, [VALID_EVENT, second_event])

    assert update_event_fields(
        calendar_path,
        1,
        {"start": "Monday 9am", "end": "Monday 10am"},
    )

    saved_events = json.loads(calendar_path.read_text(encoding="utf-8"))
    assert saved_events == [
        VALID_EVENT,
        second_event | {"start": "Monday 9am", "end": "Monday 10am"},
    ]
