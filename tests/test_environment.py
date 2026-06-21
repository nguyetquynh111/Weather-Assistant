from importlib.metadata import PackageNotFoundError, version

import pytest


EXPECTED_DEPENDENCIES = {
    "requests": "2.34.2",
    "python-dotenv": "1.2.2",
    "pytest": "9.0.3",
}


def test_required_dependencies_are_installed() -> None:
    installed = {name: version(name) for name in EXPECTED_DEPENDENCIES}

    assert installed == EXPECTED_DEPENDENCIES


def test_missing_dependency_reports_an_error() -> None:
    with pytest.raises(PackageNotFoundError):
        version("weather-assistant-missing-package")
