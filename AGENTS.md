# AGENTS.md

You are helping build the Weather-Aware Personal Assistant product.

## Product Context

This is a CLI-based personal assistant that reads a local schedule, fetches weather data, and gives practical advice for the user's day.

## Source of Truth

Use these documents as the source of truth:

* `PRD.md` for product goals, users, MVP scope, and non-goals.
* `specs.md` for app behavior, commands, schemas, validation, outputs, and advice logic.
* `tech.md` for architecture, modules, data flow, provider integration, and testing strategy.
* `rules.md` for coding standards and engineering guardrails.
* `tickets.md` for implementation tasks.

Do not duplicate requirements across files. If a detail belongs in a specific document, keep it there.

## Working Rules

Before coding:

1. Read the relevant docs.
2. Identify the exact ticket or requirement being implemented.
3. Explain the planned changes briefly.
4. Only modify files needed for the current task.

While coding:

1. Keep the implementation simple and maintainable.
2. Prefer small functions with clear names.
3. Validate inputs before using them.
4. Handle weather API failures gracefully.
5. Avoid hardcoded user-specific data.
6. Do not introduce unnecessary frameworks.
7. Do not rewrite the whole project unless explicitly asked.

After coding:

1. Run available tests.
2. Add or update tests for changed behavior.
3. Summarize changed files.
4. Mention anything not completed or not tested.

## Architecture Expectations

The app should be organized around clear responsibilities:

* CLI / REPL layer
* Schedule loading and validation
* Weather provider client
* Advice generation logic
* Configuration handling
* Error handling
* Tests

Keep product logic separate from CLI display logic.

## Output Style

When reporting back, use this format:

1. What changed
2. Files modified
3. Tests run
4. Notes / limitations
