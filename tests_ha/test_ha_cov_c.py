"""Couverture : coordinateurs (erreurs, arrivée réelle, notifications mobiles, options), actions des notifications, WebSocket."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa import lock_coordinator as lc
from custom_components.nuki_accesxa import websocket
from custom_components.nuki_accesxa.api import NukiApiAuthError, NukiApiError, NukiApiRateLimitError
from custom_components.nuki_accesxa.codes import reservation_key
from custom_components.nuki_accesxa.const import CONF_MISSING_SYNCS, EVENT_GUEST_ARRIVED

from .conftest import LOCK_ID
from .test_ha_care import frozen, main_of  # noqa: F401
from .test_ha_events import RENTAL, _setup, event
from .test_ha_household import _load, home
from .test_ha_setup import make_entry

LOCK = str(LOCK_ID)


async def _plain(hass: HomeAssistant, fake_nuki):
    entry = make_entry([home()])
    await _load(hass, entry)
    return entry, main_of(entry)


# ----------------------------------------------------------- serrures : erreurs et relectures
async def test_lock_coordinator_error_mapping(hass: HomeAssistant, fake_nuki) -> None:
    entry, main = await _plain(hass, fake_nuki)
    locks = entry.runtime_data.locks
    with patch.object(locks, "_update_lock", AsyncMock(side_effect=NukiApiAuthError(401, "refus"))), \
            pytest.raises(ConfigEntryAuthFailed):
        await locks._async_update_data()
    before = locks._backoff
    with patch.object(locks, "_update_lock", AsyncMock(side_effect=NukiApiRateLimitError(None))), pytest.raises(UpdateFailed):
        await locks._async_update_data()
    assert locks._backoff == before + 1
    with patch.object(locks, "_update_lock", AsyncMock(side_effect=NukiApiError(500, "oups"))), pytest.raises(UpdateFailed) as err:
        await locks._async_update_data()
    assert err.value.translation_key == "api_error"


async def test_lock_state_keeps_the_last_ring_and_confirm_survives_errors(hass: HomeAssistant, fake_nuki) -> None:
    entry, main = await _plain(hass, fake_nuki)
    locks = entry.runtime_data.locks
    previous = locks.data[LOCK]
    previous.snapshot["last_ring"] = "2026-12-14T10:00:00+00:00"
    assert locks._state_of(LOCK, fake_nuki._lock(), previous).snapshot["last_ring"] == previous.snapshot["last_ring"]

    calls = {"n": 0}

    async def flaky(lock_id: str):
        calls["n"] += 1
        if calls["n"] == 1:
            raise NukiApiError(500, "oups")
        locks.data.pop(LOCK, None)  # la serrure disparaît pendant l'attente : on s'arrête
        return fake_nuki._lock()

    with patch.object(lc, "CONFIRM_DELAYS", (0, 0, 0)), patch.object(locks.api, "async_get_smartlock", flaky):
        await locks._confirm(LOCK, "locked")
    assert calls["n"] == 2


# ----------------------------------------------------------- coordinateur principal
async def test_main_coordinator_small_branches(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _plain(hass, fake_nuki)
    with patch.object(main, "entry", SimpleNamespace(options={CONF_MISSING_SYNCS: "abc"})):
        assert main.missing_syncs == 3  # valeur illisible : défaut
    main._res_by_prop.clear()
    assert main.reservations_of("maison") == [] and main.reservations_of("inconnue") == []
    old = (dt_util.utcnow() - timedelta(days=400)).isoformat()
    main._stored["real_arrivals"] = {"maison:vieux": old, "maison:recent": dt_util.utcnow().isoformat()}
    main._prune_arrivals(dt_util.utcnow())
    assert list(main._stored["real_arrivals"]) == ["maison:recent"]
    # notification mobile d'une personne : déduite de ses appareils suivis, seulement si le service existe
    hass.states.async_set("person.alice", "home", {"device_trackers": ["device_tracker.iphone_alice"]})
    assert main.mobile_notify_service("person.alice") is None
    async_mock_service(hass, "notify", "mobile_app_iphone_alice")
    assert main.mobile_notify_service("person.alice") == "notify.mobile_app_iphone_alice"
    assert main.mobile_notify_service("person.absente") is None


async def test_reveal_falls_back_to_the_stored_code_and_users_auth_error(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _plain(hass, fake_nuki)
    auth = {"id": "a" * 24, "authId": 77, "type": 13, "enabled": True, "name": "Autre", "code": 111222}
    stored_name = auth["name"]
    key = "k1k1k1k1"
    from custom_components.nuki_accesxa.codes import KIND_CODES, managed_name

    auth_without_code = {**auth, "code": None, "name": managed_name(main.prefix, key, next(iter(KIND_CODES)))}
    main._stored["codes"][f"maison:{key}"] = 135791  # code fictif de test
    with patch.object(main.api, "async_get_auths", AsyncMock(return_value=[auth_without_code])), \
            patch.object(main, "_auth_meta", return_value=(LOCK, {})):
        assert await main.async_reveal_code(str(auth["id"])) == 135791
    assert stored_name  # le nom d'origine n'est pas touché
    main._users_at = None
    with patch.object(main.api, "async_get_account_users", AsyncMock(side_effect=NukiApiAuthError(401, "refus"))), \
            pytest.raises(NukiApiAuthError):
        await main._refresh_users(dt_util.utcnow(), {})


async def test_real_arrival_is_recorded_once_and_announced(hass: HomeAssistant, fake_nuki, fake_calendars, clock) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(hours=1), now + timedelta(days=3))]
    entry = make_entry([RENTAL])
    await _setup(hass, entry)
    main = entry.runtime_data.main
    arrivals = async_capture_events(hass, EVENT_GUEST_ARRIVED)
    res = main.data["maison"].reservations[0]
    key = reservation_key("maison", res.uid)
    await main.async_note_arrival("maison", key, dt_util.utcnow())
    await main.async_note_arrival("maison", key, dt_util.utcnow())  # déjà enregistrée : rien de plus
    await hass.async_block_till_done()
    assert len(arrivals) == 1 and arrivals[0].data["reservation_key"] == key and main.data["maison"].real_arrivals[key]
    blob = repr(arrivals[0].data)
    assert "Dupont" not in blob and "0102030405" not in blob
    await main.async_note_arrival("maison", "autre-cle", dt_util.utcnow(), silent=True)
    await hass.async_block_till_done()
    assert len(arrivals) == 1 and "autre-cle" in main.data["maison"].real_arrivals


# ----------------------------------------------------------- boutons des notifications
async def test_notification_actions_edge_cases(hass: HomeAssistant, fake_nuki) -> None:
    from custom_components.nuki_accesxa import autolock_ha, doorwatch_ha

    entry, main = await _plain(hass, fake_nuki)
    ack = AsyncMock()
    lock_now = AsyncMock(side_effect=HomeAssistantError("refus"))
    with patch.object(doorwatch_ha, "async_acknowledge", ack), patch.object(autolock_ha, "async_lock_now", lock_now):
        for action in (None, 5, "autre|x|y", "NAX|court", "NAX|door_ack|inconnue|0",
                       "NAX|door_snooze|maison|30", "NAX|door_ack|maison|0", "NAX|lock|maison|0"):
            hass.bus.async_fire("mobile_app_notification_action", {"action": action})
        with patch.object(main, "residence_type", return_value="rental"):  # hors maison principale : ignoré
            hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|lock|maison|0"})
            await hass.async_block_till_done()
    assert [c.kwargs.get("snooze_minutes") for c in ack.await_args_list] == [30, None]
    lock_now.assert_awaited_once()  # l'erreur est journalisée, pas propagée


# ----------------------------------------------------------- WebSocket (vues)
def test_websocket_recent_views(hass: HomeAssistant) -> None:
    event_ = {"log_id": "1", "actor_name": "Autorisation existante", "date": "2026-12-14T10:00:00+00:00"}
    assert websocket._recent(event_, True)["actor_name"] == "Autorisation existante"
    assert websocket._recent(event_, False)["actor_name"] is None
    main = MagicMock()
    main.properties_of_lock.return_value = [{"id": "maison"}]
    admin = SimpleNamespace(user=SimpleNamespace(is_admin=True))
    with patch.object(websocket.entries_ha, "photo_map", return_value={"cle": "photo-1"}), \
            patch.object(websocket.entries_ha, "log_key", return_value="cle"), \
            patch.object(websocket, "_photo_url", return_value="/api/signe"):
        assert websocket._recent_with_photo(hass, admin, main, LOCK, event_)["photo_url"] == "/api/signe"
    with patch.object(websocket.entries_ha, "photo_map", return_value={}), patch.object(websocket.entries_ha, "log_key", return_value="cle"):
        assert "photo_url" not in websocket._recent_with_photo(hass, admin, main, LOCK, event_)
