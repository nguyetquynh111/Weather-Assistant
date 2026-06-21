import pytest

from src.config import (
    ConfigurationError,
    REQUIRED_OPENROUTER_MODEL,
    Settings,
    load_settings,
)


VALID_ENVIRONMENT = {
    "OPENWEATHER_API_KEY": "weather-secret",
    "OPENROUTER_API_KEY": "router-secret",
    "OPENROUTER_MODEL": REQUIRED_OPENROUTER_MODEL,
}


def test_load_settings_returns_valid_settings() -> None:
    assert load_settings(VALID_ENVIRONMENT) == Settings(
        openweather_api_key="weather-secret",
        openrouter_api_key="router-secret",
        openrouter_model=REQUIRED_OPENROUTER_MODEL,
    )


def test_load_settings_reports_missing_variable_without_leaking_secrets() -> None:
    environment = VALID_ENVIRONMENT | {"OPENWEATHER_API_KEY": ""}

    with pytest.raises(ConfigurationError) as error:
        load_settings(environment)

    message = str(error.value)
    assert "OPENWEATHER_API_KEY" in message
    assert "router-secret" not in message


def test_load_settings_rejects_invalid_model_without_leaking_secrets() -> None:
    environment = VALID_ENVIRONMENT | {"OPENROUTER_MODEL": "unsupported-model"}

    with pytest.raises(ConfigurationError) as error:
        load_settings(environment)

    message = str(error.value)
    assert REQUIRED_OPENROUTER_MODEL in message
    assert "weather-secret" not in message
    assert "router-secret" not in message
