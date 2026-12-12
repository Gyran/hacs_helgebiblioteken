"""A transient Arena hiccup must not force the user to log in again."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState

from custom_components.helgebiblioteken.api import (
    MAX_CONSECUTIVE_LOGIN_FAILURES,
    SESSION_IDLE_TIMEOUT,
    HelgebibliotekenApiClient,
    HelgebibliotekenApiClientAuthenticationError,
    HelgebibliotekenApiClientCommunicationError,
    HelgebibliotekenApiClientLoginFailedError,
    HelgebibliotekenApiClientSessionExpiredError,
)
from custom_components.helgebiblioteken.const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry

OVERVIEW_HTML = (
    '<html><body><a class="arena-logout-link">Logga ut</a>'
    '<div id="p_p_id_loansWicket_WAR_arenaportlet_">Lån saknas</div>'
    "</body></html>"
)
EXPIRED_HTML = "<html><body>Du har inte loggat in</body></html>"


def _client() -> HelgebibliotekenApiClient:
    return HelgebibliotekenApiClient("1212121234", "1234", MagicMock())


def _logged_in(client: HelgebibliotekenApiClient) -> None:
    client._logged_in = True
    client._mark_active()


def _rejected() -> HelgebibliotekenApiClientLoginFailedError:
    return HelgebibliotekenApiClientLoginFailedError("not logged in")


async def test_rejections_need_several_in_a_row_before_auth_error() -> None:
    client = _client()
    with patch.object(client, "_async_login", AsyncMock(side_effect=_rejected())):
        for _ in range(MAX_CONSECUTIVE_LOGIN_FAILURES - 1):
            with pytest.raises(HelgebibliotekenApiClientLoginFailedError):
                await client.async_login()
        with pytest.raises(
            HelgebibliotekenApiClientAuthenticationError, match="in a row"
        ):
            await client.async_login()


async def test_successful_login_resets_rejection_count() -> None:
    client = _client()
    with patch.object(
        client, "_async_login", AsyncMock(side_effect=_rejected())
    ) as login:
        for _ in range(MAX_CONSECUTIVE_LOGIN_FAILURES - 1):
            with pytest.raises(HelgebibliotekenApiClientLoginFailedError):
                await client.async_login()

        login.side_effect = None
        await client.async_login()
        assert client._consecutive_login_failures == 0

        client._logged_in = False
        login.side_effect = _rejected()
        for _ in range(MAX_CONSECUTIVE_LOGIN_FAILURES - 1):
            with pytest.raises(HelgebibliotekenApiClientLoginFailedError):
                await client.async_login()


async def test_explicit_credential_error_is_auth_error_at_once() -> None:
    client = _client()
    error = HelgebibliotekenApiClientAuthenticationError("Invalid credentials")
    with (
        patch.object(client, "_async_login", AsyncMock(side_effect=error)),
        pytest.raises(HelgebibliotekenApiClientAuthenticationError),
    ):
        await client.async_login()


async def test_timeouts_do_not_count_toward_reauth() -> None:
    client = _client()
    timeout = HelgebibliotekenApiClientCommunicationError("Timeout error during login")
    with patch.object(client, "_async_login", AsyncMock(side_effect=timeout)):
        for _ in range(MAX_CONSECUTIVE_LOGIN_FAILURES + 2):
            with pytest.raises(HelgebibliotekenApiClientCommunicationError):
                await client.async_login()
    assert client._consecutive_login_failures == 0


async def test_recent_session_is_reused() -> None:
    client = _client()
    _logged_in(client)
    with patch.object(client, "_async_login", AsyncMock()) as login:
        await client.async_login()
    login.assert_not_called()


async def test_idle_session_logs_in_again_before_fetching() -> None:
    client = _client()
    _logged_in(client)
    client._last_activity -= SESSION_IDLE_TIMEOUT + 1
    with patch.object(client, "_async_login", AsyncMock()) as login:
        await client.async_login()
    login.assert_called_once()


async def test_overview_page_keeps_session_fresh() -> None:
    client = _client()
    client._logged_in = True
    client._last_activity = 0.0
    client._verify_overview_logged_in(OVERVIEW_HTML)
    assert not client._session_probably_expired()


async def test_expired_session_relogs_and_retries_fetch() -> None:
    client = _client()
    _logged_in(client)

    async def relogin() -> None:
        client._logged_in = True

    pages = AsyncMock(side_effect=[(EXPIRED_HTML, ""), (OVERVIEW_HTML, "")])
    with (
        patch.object(client, "_async_login", AsyncMock(side_effect=relogin)) as login,
        patch.object(client, "_async_request", pages),
    ):
        loans, reservations = await client._async_get_account_data()
    assert (loans, reservations) == ([], [])
    login.assert_called_once()


async def test_rejected_relogin_during_fetch_is_not_auth_error() -> None:
    """The 2026-12-12 case: session gone, then one rejected re-login."""
    client = _client()
    _logged_in(client)
    with (
        patch.object(client, "_async_login", AsyncMock(side_effect=_rejected())),
        patch.object(
            client, "_async_request", AsyncMock(return_value=(EXPIRED_HTML, ""))
        ),
        pytest.raises(HelgebibliotekenApiClientLoginFailedError),
    ):
        await client._async_get_account_data()


async def test_401_during_login_is_a_rejection_not_bad_pin() -> None:
    client = _client()
    expired = HelgebibliotekenApiClientSessionExpiredError("Session expired")
    with (
        patch.object(client, "_async_request", AsyncMock(side_effect=expired)),
        pytest.raises(HelgebibliotekenApiClientLoginFailedError),
    ):
        await client.async_login()


async def test_login_rejection_is_update_failed_not_reauth(
    hass: HomeAssistant, mock_api, mock_entry: MockConfigEntry
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    mock_api["get_data"].side_effect = _rejected()
    coordinator = mock_entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    assert not coordinator.last_update_success
    assert mock_entry.state is ConfigEntryState.LOADED
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)

    mock_api["get_data"].side_effect = None
    await coordinator.async_refresh()
    assert coordinator.last_update_success


async def test_repeated_rejections_start_reauth(
    hass: HomeAssistant, mock_api, mock_entry: MockConfigEntry
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    mock_api["get_data"].side_effect = HelgebibliotekenApiClientAuthenticationError(
        "Login rejected 3 times in a row"
    )
    await mock_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]
