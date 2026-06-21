import os
from collections.abc import Mapping
from dataclasses import dataclass


REQUIRED_OPENROUTER_MODEL = "google/gemini-3.5-flash"
REQUIRED_VARIABLES = (
    "OPENWEATHER_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL",
)


class ConfigurationError(ValueError):
    """Raised when required application settings are missing or invalid."""


@dataclass(frozen=True)
class Settings:
    openweather_api_key: str
    openrouter_api_key: str
    openrouter_model: str


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Return validated settings from the preloaded process environment."""
    source = os.environ if environ is None else environ
    values = {name: source.get(name, "").strip() for name in REQUIRED_VARIABLES}
    missing = [name for name, value in values.items() if not value]

    if missing:
        raise ConfigurationError(
            f"Missing required environment variables: {', '.join(missing)}"
        )

    if values["OPENROUTER_MODEL"] != REQUIRED_OPENROUTER_MODEL:
        raise ConfigurationError(
            f"OPENROUTER_MODEL must be {REQUIRED_OPENROUTER_MODEL}"
        )

    return Settings(
        openweather_api_key=values["OPENWEATHER_API_KEY"],
        openrouter_api_key=values["OPENROUTER_API_KEY"],
        openrouter_model=values["OPENROUTER_MODEL"],
    )
