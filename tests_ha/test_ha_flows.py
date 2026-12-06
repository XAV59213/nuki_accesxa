"""Assistants de configuration (erreurs, réauthentification, reconfiguration, import guidé), WebSocket, services, appareils."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from custom_components.nuki_accesxa.api import NukiApiAuthError, NukiApiError
from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import FAKE_TOKEN, ICS_TEXT, LOCK_ID
from .test_ha_events import RENTAL, event
from .conftest import async_wait_initial_sync, device_by_identifier
from .test_ha_setup import make_entry


async def _loaded(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)


# ------------------------------------------------------------------ configuration initiale
@pytest.mark.parametrize(("error", "expected"), [
    (NukiApiAuthError(401, "x"), "invalid_auth"), (NukiApiError(500, "x"), "cannot_connect"), (None, "no_locks"),
])
async def test_user_step_errors_then_recovers(hass: HomeAssistant, fake_nuki, error, expected) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    target = "custom_components.nuki_accesxa.config_flow._fetch_locks"
    with patch(target, side_effect=error) if error else patch(target, return_value={}):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": FAKE_TOKEN})
    assert result["type"] is FlowResultType.FORM and result["errors"] == {"base": expected}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": FAKE_TOKEN})
    assert result["step_id"] == "residence"


async def test_only_one_entry_is_allowed(hass: HomeAssistant, fake_nuki) -> None:
    await _loaded(hass, make_entry())
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_rental_property_needs_a_calendar_source(hass: HomeAssistant, fake_nuki) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": FAKE_TOKEN})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"residence_type": "rental"})
    assert result["step_id"] == "property"
    form = {"name": "Gîte", "smartlock_ids": [str(LOCK_ID)], "checkin_time": "16:00:00", "checkout_time": "10:00:00",
            "margin_before_min": 0, "margin_after_min": 0, "create_days_before": 2}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], form)
    assert result["type"] is FlowResultType.FORM and result["errors"] == {"base": "no_source"}


# ------------------------------------------------------------------ réauthentification, reconfiguration
async def test_reauth_updates_the_token(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _loaded(hass, entry)
    result = await entry.start_reauth_flow(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "reauth_confirm"
    with patch("custom_components.nuki_accesxa.config_flow._fetch_locks", side_effect=NukiApiAuthError(401, "x")):
        bad = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": "wrong"})
    assert bad["errors"] == {"base": "invalid_auth"}
    done = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": "new-fake-token"})
    assert done["type"] is FlowResultType.ABORT and done["reason"] == "reauth_successful"
    assert entry.data["token"] == "new-fake-token"


async def test_reconfigure_updates_the_token(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _loaded(hass, entry)
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "reconfigure"
    with patch("custom_components.nuki_accesxa.config_flow._fetch_locks", side_effect=NukiApiError(None, "x")):
        bad = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": "x"})
    assert bad["errors"] == {"base": "cannot_connect"}
    done = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": "another-fake-token"})
    assert done["reason"] == "reconfigure_successful" and entry.data["token"] == "another-fake-token"


# ------------------------------------------------------------------ import guidé : rattacher un calendrier
async def _attach_flow(hass: HomeAssistant, entry):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert "attach_calendar" in flow["menu_options"]
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "attach_calendar"})
    assert flow["step_id"] == "attach_calendar"
    return await hass.config_entries.options.async_configure(flow["flow_id"], {"property": "maison"})


async def test_attach_calendar_previews_then_saves(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = []
    fake_calendars.events["calendar.nouveau"] = [
        event(now + timedelta(days=3), now + timedelta(days=6), "Reserved (Jean Dupont)"),
        event(now + timedelta(days=20), now + timedelta(days=22)),
    ]
    entry = make_entry([RENTAL])
    await _loaded(hass, entry)
    flow = await _attach_flow(hass, entry)
    assert flow["step_id"] == "attach_calendar_source"
    # Rien à rattacher : la source existe déjà.
    same = await hass.config_entries.options.async_configure(flow["flow_id"], {"calendar_entities": ["calendar.test"]})
    assert same["errors"] == {"base": "already_attached"}
    nothing = await hass.config_entries.options.async_configure(flow["flow_id"], {})
    assert nothing["errors"] == {"base": "no_source"}
    # Source illisible : message d'erreur, rien n'est enregistré.
    broken = await hass.config_entries.options.async_configure(flow["flow_id"], {"calendar_entities": ["calendar.inconnu"]})
    assert broken["errors"] == {"base": "calendar_unreachable"}
    assert entry.options["properties"][0]["calendar_entities"] == ["calendar.test"]
    # Source valide : aperçu (dates et nuits, jamais de nom), puis confirmation.
    preview = await hass.config_entries.options.async_configure(flow["flow_id"], {"calendar_entities": ["calendar.nouveau"]})
    assert preview["type"] is FlowResultType.MENU and preview["step_id"] == "attach_calendar_confirm"
    placeholders = preview["description_placeholders"]
    assert placeholders["total"] == "2" and placeholders["upcoming"] == "2" and placeholders["property"] == "Maison"
    assert "3 night(s)" in placeholders["list"] and "2 night(s)" in placeholders["list"]
    assert "Dupont" not in repr(placeholders)
    assert entry.options["properties"][0]["calendar_entities"] == ["calendar.test"]  # pas encore enregistré
    done = await hass.config_entries.options.async_configure(preview["flow_id"], {"next_step_id": "attach_calendar_apply"})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert done["data"]["properties"][0]["calendar_entities"] == ["calendar.test", "calendar.nouveau"]
    assert fake_nuki.writes == []


async def test_attach_ical_url_previews_and_can_go_back(hass: HomeAssistant, fake_nuki, fake_calendars, aioclient_mock) -> None:
    fake_calendars.events["calendar.test"] = []
    aioclient_mock.get("https://ical.example.test/a.ics", text=ICS_TEXT)
    entry = make_entry([RENTAL])
    await _loaded(hass, entry)
    flow = await _attach_flow(hass, entry)
    preview = await hass.config_entries.options.async_configure(flow["flow_id"], {"ical_urls": ["https://ical.example.test/a.ics"]})
    assert preview["step_id"] == "attach_calendar_confirm"
    assert preview["description_placeholders"]["total"] == "2"
    back = await hass.config_entries.options.async_configure(preview["flow_id"], {"next_step_id": "attach_calendar_source"})
    assert back["type"] is FlowResultType.FORM and back["step_id"] == "attach_calendar_source"
    aioclient_mock.clear_requests()
    aioclient_mock.get("https://ical.example.test/b.ics", exc=TimeoutError())
    broken = await hass.config_entries.options.async_configure(back["flow_id"], {"ical_urls": ["https://ical.example.test/b.ics"]})
    assert broken["errors"] == {"base": "calendar_unreachable"}


async def test_attach_calendar_aborts_without_a_rental_property(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()  # résidence principale uniquement
    await _loaded(hass, entry)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "attach_calendar"})
    assert flow["type"] is FlowResultType.ABORT and flow["reason"] == "no_rental"


# ------------------------------------------------------------------ WebSocket (cartes) et service refresh
async def test_websocket_overview_stays_and_status(hass: HomeAssistant, hass_ws_client, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now + timedelta(days=2), now + timedelta(days=4), "Reserved (Jean Dupont)")]
    entry = make_entry([RENTAL])
    await _loaded(hass, entry)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    overview = (await client.receive_json())["result"]
    home = overview["properties"][0]
    assert home["id"] == "maison" and home["next"]["nights"] == 2 and home["current"] is None
    assert overview["locks"][str(LOCK_ID)]["snapshot"]["battery_pct"] == 90

    await client.send_json_auto_id({
        "type": "nuki_accesxa/stays", "start": now.isoformat(), "end": (now + timedelta(days=14)).isoformat()})
    stays = (await client.receive_json())["result"]["stays"]
    assert len(stays) == 1 and "Dupont" not in repr(stays)

    await client.send_json_auto_id({"type": "nuki_accesxa/status"})
    status = (await client.receive_json())["result"]
    assert status["is_admin"] is True and len(status["entries"]) == 1
    e = status["entries"][0]
    assert e["level"] == "ok" and e["last_sync"] and e["last_sync_locks"] and e["pending"] == 0
    assert e["interval_s"] > 0 and e["api"]["limit_per_minute"] == 100 and e["api"]["limit_per_hour"] == 1000
    assert e["locks"][0]["limit"] == 200 and e["locks"][0]["soft_limit"] == 190
    assert e["errors"] == [] and e["issues"] == []
    assert "token" not in repr(status).lower() and FAKE_TOKEN not in repr(status)


async def test_status_reports_calendar_error_and_repair(hass: HomeAssistant, hass_ws_client, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([RENTAL])
    await _loaded(hass, entry)
    del fake_calendars.events["calendar.test"]
    await entry.runtime_data.main.async_refresh()
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/status"})
    e = (await client.receive_json())["result"]["entries"][0]
    assert e["errors"] == [{"property_id": "maison", "property_name": "Maison", "kind": "calendar"}]
    assert [i["key"] for i in e["issues"]] == ["calendar_unreachable"] and e["issues"][0]["fixable"] is True
    assert e["level"] == "warning"


async def test_refresh_service_synchronises_both_coordinators(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([RENTAL])
    await _loaded(hass, entry)
    before = (entry.runtime_data.main.last_sync, entry.runtime_data.locks.last_sync)
    await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)
    after = (entry.runtime_data.main.last_sync, entry.runtime_data.locks.last_sync)
    assert after[0] > before[0] and after[1] > before[1]
    assert fake_nuki.writes == []


# ------------------------------------------------------------------ appareils périmés
async def test_stale_devices_are_removed_and_current_ones_are_protected(hass: HomeAssistant, fake_nuki) -> None:
    from custom_components.nuki_accesxa import async_remove_config_entry_device

    entry = make_entry()
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    old = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, "ancien")})
    old_lock = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, "lock_2222222222")})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    assert devices.async_get(old.id) is None and devices.async_get(old_lock.id) is None
    current = device_by_identifier(hass, (DOMAIN, "maison"), entry)
    assert current is not None
    assert await async_remove_config_entry_device(hass, entry, current) is False  # appareil encore configuré
    ghost = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, "fantome")})
    assert await async_remove_config_entry_device(hass, entry, ghost) is True
