"""M6 : départ anticipé (service ``early_checkout``) et capteur « État du séjour » (aucun nom, aucun code)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.nuki_accesxa import coordinator as coordinator_module
from custom_components.nuki_accesxa.api import NukiApiError
from custom_components.nuki_accesxa.const import DOMAIN, EVENT_DEPARTURE

from .test_ha_care import main_of
from .test_ha_events import RENTAL, event
from .test_ha_household import _load
from .test_ha_setup import PROPERTY, make_entry


@pytest.fixture(autouse=True)
def quick_waits():
    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.3), patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.1), \
            patch.object(coordinator_module, "API_PAUSE", 0):
        yield


def guest(fake_nuki) -> list[dict]:
    return [a for a in fake_nuki.auths if "VOY-" in (a.get("name") or "")]


def stay_sensor(hass: HomeAssistant):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "maison_stay_state")
    assert entity_id
    return hass.states.get(entity_id)


async def checkout(hass: HomeAssistant, **data) -> dict:
    result: dict = await hass.services.async_call(DOMAIN, "early_checkout", {"property_id": "maison", **data},
                                                  blocking=True, return_response=True)
    return result


async def test_early_checkout_ends_code_fires_departure_and_survives_restart(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(days=2))]
    departures = async_capture_events(hass, EVENT_DEPARTURE)
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    main = main_of(entry)
    assert len(guest(fake_nuki)) == 1
    state = stay_sensor(hass)
    assert state.state == "checked_in" and state.attributes["source"] == "automatic"
    assert "Jean" not in str(state.attributes) and "0102" not in str(state.attributes)
    assert main.current_occupancy("maison")["current"] is not None
    result = await checkout(hass)
    key = result["reservation_key"]
    assert result["codes_deleted"] == 1 and result["codes_pending"] == 0 and not result["already"]
    assert guest(fake_nuki) == [] and len(departures) == 1
    assert departures[0].data["early_checkout"] is True and departures[0].data["reservation_key"] == key
    assert "Jean" not in str(departures[0].data)
    await hass.async_block_till_done()
    state = stay_sensor(hass)
    assert state.state == "checked_out" and state.attributes["source"] == "early_checkout"
    assert state.attributes["reservation_key"] == key
    assert main.current_occupancy("maison")["current"] is None
    assert main.data["maison"].code_status[key] == "deleted"
    # idempotent
    again = await checkout(hass, reservation_key=key)
    assert again["already"] is True and len(departures) == 1
    # synchro suivante + redémarrage : le code n'est jamais recréé, le départ n'est pas ré-annoncé
    puts = len(fake_nuki.puts)
    await main.async_refresh()
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    main = main_of(entry)
    await main.async_refresh()
    await main._async_tick(dt_util.utcnow())
    await hass.async_block_till_done()
    assert len(fake_nuki.puts) == puts and guest(fake_nuki) == [] and len(departures) == 1
    assert stay_sensor(hass).state == "checked_out"


async def test_early_checkout_delete_not_applied_is_pending_then_retried(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(days=2))]
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    fake_nuki.drop_deletes = True
    result = await checkout(hass)
    assert result["codes_deleted"] == 0 and result["codes_pending"] == 1 and len(guest(fake_nuki)) == 1


async def test_early_checkout_nuki_error_is_pending(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(days=2))]
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    main = main_of(entry)
    with patch.object(main.api, "async_get_auths", side_effect=NukiApiError(503, "down")):
        result = await checkout(hass)
    assert result["codes_pending"] == 1 and len(guest(fake_nuki)) == 1
    await main.async_refresh()  # la synchronisation suivante supprime le code (plus attendu)
    await hass.async_block_till_done()
    assert guest(fake_nuki) == []


async def test_early_checkout_errors(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now + timedelta(days=1), now + timedelta(days=2))]
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    with pytest.raises(HomeAssistantError) as err:
        await checkout(hass)  # séjour à venir seulement
    assert err.value.translation_key == "checkout_no_stay"
    with pytest.raises(HomeAssistantError) as err:
        await checkout(hass, reservation_key="deadbeef")
    assert err.value.translation_key == "checkout_no_stay"
    main = main_of(entry)
    with pytest.raises(HomeAssistantError) as err:
        await main.async_early_checkout("nulle-part")
    assert err.value.translation_key == "unknown_property"
    state = stay_sensor(hass)
    assert state.state in ("no_reservation", "awaiting_checkin")


async def test_early_checkout_refused_for_a_primary_home(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([PROPERTY])
    await _load(hass, entry)
    with pytest.raises(HomeAssistantError) as err:
        await main_of(entry).async_early_checkout("maison")
    assert err.value.translation_key == "checkout_not_rental"
    assert er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "maison_stay_state") is None


async def test_old_checkouts_are_pruned(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    main = main_of(entry)
    old = (dt_util.utcnow() - timedelta(days=5)).isoformat()
    main._stored["checked_out"] = {
        "maison:aaaaaaaa": {"at": old, "end": old}, "maison:bbbbbbbb": {"at": old, "end": dt_util.utcnow().isoformat()},
        "maison:cccccccc": {"at": old, "end": "?"}, "maison:dddddddd": "?",
    }
    await main.async_refresh()
    assert list(main._stored["checked_out"]) == ["maison:bbbbbbbb"]
    assert main.checked_out_of("maison") == {"bbbbbbbb": old}
