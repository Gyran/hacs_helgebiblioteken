"""Setup, unload and coordinator error handling."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.helpers import entity_registry as er

from custom_components.helgebiblioteken.api import (
    HelgebibliotekenApiClientAuthenticationError,
    HelgebibliotekenApiClientCommunicationError,
)
from custom_components.helgebiblioteken.const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant, State
    from pytest_homeassistant_custom_component.common import MockConfigEntry


def _loan_count_state(hass: HomeAssistant, entry: MockConfigEntry) -> State | None:
    """Find the loan count sensor through its unique id, which must stay stable."""
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_helgebiblioteken_loan_count"
    )
    assert entity_id is not None
    return hass.states.get(entity_id)


async def test_setup_and_unload(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.LOADED

    state = _loan_count_state(hass, mock_entry)
    assert state is not None
    assert state.state == "1"
    assert hass.services.has_service(DOMAIN, "refresh")

    session = mock_entry.runtime_data.session
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.NOT_LOADED
    assert session.closed


async def test_setup_auth_error_starts_reauth(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api["get_data"].side_effect = HelgebibliotekenApiClientAuthenticationError(
        "bad pin"
    )
    mock_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_setup_connection_error_retries(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api["get_data"].side_effect = HelgebibliotekenApiClientCommunicationError(
        "timeout"
    )
    mock_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY


async def test_failed_refresh_keeps_last_data(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    mock_api["get_data"].side_effect = HelgebibliotekenApiClientCommunicationError(
        "timeout"
    )
    coordinator = mock_entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    assert not coordinator.last_update_success
    assert _loan_count_state(hass, mock_entry).state == "1"
