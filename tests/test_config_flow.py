"""Config and reauth flow tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResultType

from custom_components.helgebiblioteken.api import (
    HelgebibliotekenApiClientAuthenticationError,
    HelgebibliotekenApiClientCommunicationError,
    HelgebibliotekenApiClientError,
    HelgebibliotekenApiClientLoginFailedError,
)
from custom_components.helgebiblioteken.const import DOMAIN

from .conftest import PERSONNUMMER, PIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

USER = {CONF_USERNAME: PERSONNUMMER, CONF_PASSWORD: PIN}


async def test_user_flow_creates_entry(hass: HomeAssistant, mock_api) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == PERSONNUMMER
    assert result["data"] == USER
    assert result["result"].unique_id == PERSONNUMMER


async def test_user_flow_normalizes_personnummer(hass: HomeAssistant, mock_api) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER, CONF_USERNAME: "20121212-1212"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_USERNAME] == PERSONNUMMER


async def test_user_flow_invalid_personnummer(hass: HomeAssistant, mock_api) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER, CONF_USERNAME: "12345"}
    )
    assert result["errors"] == {"base": "invalid_personnummer"}
    mock_api["login"].assert_not_called()


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (HelgebibliotekenApiClientAuthenticationError("bad pin"), "auth"),
        (HelgebibliotekenApiClientLoginFailedError("not logged in"), "auth"),
        (HelgebibliotekenApiClientCommunicationError("timeout"), "connection"),
        (HelgebibliotekenApiClientError("boom"), "unknown"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, mock_api, error: Exception, expected: str
) -> None:
    mock_api["login"].side_effect = error
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected}

    mock_api["login"].side_effect = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_aborts_when_already_configured(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_updates_and_reloads(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await mock_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER, CONF_PASSWORD: "9876"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_entry.data[CONF_PASSWORD] == "9876"
    assert mock_entry.data[CONF_USERNAME] == PERSONNUMMER


async def test_reauth_auth_error(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    mock_api["login"].side_effect = HelgebibliotekenApiClientAuthenticationError("no")
    result = await mock_entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    assert result["errors"] == {"base": "auth"}


async def test_reauth_rejects_other_account(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    result = await mock_entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER, CONF_USERNAME: "1111111111"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_account"
    assert mock_entry.data[CONF_USERNAME] == PERSONNUMMER
