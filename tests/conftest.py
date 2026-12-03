"""Shared fixtures for Helgebiblioteken tests."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.helgebiblioteken.const import DOMAIN

PERSONNUMMER = "1212121212"
PIN = "1234"

ACCOUNT_DATA = {
    "loans": [
        {
            "loan_id": "42",
            "title": "Sommarboken",
            "author": "Jansson, Tove",
            "due_date": "2099-01-01",
            "can_renew": True,
        }
    ],
    "loan_count": 1,
    "reservations": [],
    "reservation_count": 0,
}


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations):
    """Let HA load custom_components/helgebiblioteken."""


@pytest.fixture(autouse=True)
def _stub_frontend():
    """
    Stub the frontend dependency.

    The manifest depends on frontend for the bundled Lovelace cards, and the
    test environment has no hass_frontend package to serve.
    """
    with patch(
        "homeassistant.components.frontend.async_setup",
        AsyncMock(return_value=True),
    ):
        yield


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    """Return a config entry with stored credentials."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=PERSONNUMMER,
        title=PERSONNUMMER,
        data={CONF_USERNAME: PERSONNUMMER, CONF_PASSWORD: PIN},
    )


@pytest.fixture
def mock_api():
    """Patch the network layer: login and the account data fetch."""
    client = "custom_components.helgebiblioteken.api.HelgebibliotekenApiClient"
    with (
        patch(f"{client}.async_login", AsyncMock(return_value=None)) as login,
        patch(
            f"{client}.async_get_data",
            AsyncMock(return_value=dict(ACCOUNT_DATA)),
        ) as get_data,
    ):
        yield {"login": login, "get_data": get_data}
