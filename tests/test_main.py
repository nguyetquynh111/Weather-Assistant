from unittest.mock import Mock, call, patch

import pytest

from main import (
    HELP_TEXT,
    UNCLEAR_EVENT_FALLBACK,
    parse_event_number,
    run_advice_workflow,
    run_repl,
)


EVENT = {
    "title": "school",
    "start": "morning 9am",
    "end": "afternoon 1pm",
    "location": "Houston",
}
SECOND_EVENT = EVENT | {"title": "meeting", "location": "Austin"}


def test_repl_startup_is_quiet_and_help_lists_only_supported_commands() -> None:
    calendar_loader = Mock(return_value=[EVENT, SECOND_EVENT])
    input_func = Mock(side_effect=["help", "quit"])
    output_func = Mock()

    with patch("main.assess_event_clarity") as mock_clarity:
        with patch("main.run_advice_workflow") as mock_advice:
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

    mock_clarity.assert_not_called()
    mock_advice.assert_not_called()
    output_func.assert_has_calls(
        [
            call(
                "Welcome to the Weather-Aware Personal Assistant! "
                "I loaded 2 event(s). Type help to see commands."
            ),
            call(HELP_TEXT),
        ]
    )
    assert "events_all" in HELP_TEXT
    assert "event_{number}" in HELP_TEXT
    assert "event <number>" not in HELP_TEXT


@pytest.mark.parametrize(
    ("command", "expected_event", "event_number"),
    [
        ("event_1", EVENT, 1),
        ("event_2", SECOND_EVENT, 2),
    ],
)
def test_repl_routes_event_number_to_exactly_one_event(
    command: str,
    expected_event: dict[str, str],
    event_number: int,
) -> None:
    calendar_loader = Mock(return_value=[EVENT, SECOND_EVENT])
    input_func = Mock(side_effect=[command, "quit"])
    output_func = Mock()

    with patch("main.assess_event_clarity", return_value=(True, [], [])):
        with patch("main.run_advice_workflow", return_value="Advice text") as mock_advice:
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

    mock_advice.assert_called_once_with(expected_event, True, event_number)


def test_repl_reload_is_quiet() -> None:
    calendar_loader = Mock(side_effect=[[EVENT], [SECOND_EVENT]])
    input_func = Mock(side_effect=["reload", "quit"])
    output_func = Mock()

    with patch("main.assess_event_clarity") as mock_clarity:
        with patch("main.run_advice_workflow") as mock_advice:
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

    output_func.assert_any_call("Reloaded 1 event(s).")
    mock_clarity.assert_not_called()
    mock_advice.assert_not_called()


def test_repl_rejects_removed_commands() -> None:
    calendar_loader = Mock(return_value=[EVENT])
    input_func = Mock(
        side_effect=[
            "events",
            "advice",
            "today",
            "event 1",
            "quit",
        ]
    )
    output_func = Mock()

    with patch("main.assess_event_clarity", return_value=(True, [], [])):
        with patch("main.generate_llm_advice"):
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

    unknown_command = call("Unknown command. Type 'help' for available commands.")
    assert output_func.call_args_list.count(unknown_command) == 4


@pytest.mark.parametrize(
    ("command", "expected_error"),
    [
        ("event_0", "Event number must be between 1 and 2."),
        ("event_x", "Usage: event_{number}"),
        ("event_", "Usage: event_{number}"),
        ("event 1", "Unknown command. Type 'help' for available commands."),
        ("event_3", "Event number must be between 1 and 2."),
    ],
)
def test_repl_rejects_invalid_event_commands(
    command: str,
    expected_error: str,
) -> None:
    calendar_loader = Mock(return_value=[EVENT, SECOND_EVENT])
    input_func = Mock(side_effect=[command, "quit"])
    output_func = Mock()

    with patch("main.assess_event_clarity") as mock_clarity:
        with patch("main.run_advice_workflow") as mock_advice:
            run_repl(
                calendar_loader=calendar_loader,
                input_func=input_func,
                output_func=output_func,
            )

    mock_clarity.assert_not_called()
    mock_advice.assert_not_called()
    output_func.assert_any_call(expected_error)


def test_run_advice_workflow_shows_fallback_for_unresolved_event() -> None:
    """Test that unresolved events show fallback message."""
    result = run_advice_workflow(EVENT, False, 1)

    assert f"Event 1: {EVENT['title']}" in result
    assert UNCLEAR_EVENT_FALLBACK in result


def test_run_advice_workflow_generates_advice_for_resolved_event() -> None:
    """Test that resolved events generate LLM advice."""
    with patch("main.get_weather", return_value={"location": "Houston", "temperature": 92}):
        with patch("main.generate_llm_advice", return_value="Advice text"):
            result = run_advice_workflow(EVENT, True, 1)

    assert f"Event 1: {EVENT['title']}" in result
    assert "Advice text" in result


def test_parse_event_number_validates_input() -> None:
    """Test that parse_event_number validates event number input."""
    assert parse_event_number("event_1", 2) == 0
    assert parse_event_number("event_2", 2) == 1

    assert isinstance(parse_event_number("event 1", 2), str)
    assert isinstance(parse_event_number("event_x", 2), str)
    assert isinstance(parse_event_number("event_0", 2), str)
    assert isinstance(parse_event_number("event_3", 2), str)
