"""M1 : une création de code n'est jamais rejouée à l'aveugle (aucun doublon après un 5xx ou un délai)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.nuki_accesxa import coordinator as coordinator_module
from custom_components.nuki_accesxa.const import EVENT_CODE_CREATED

from .test_ha_013 import cleaner_auths, rental_with_cleaner
from .test_ha_care import main_of
from .test_ha_events import RENTAL, event
from .test_ha_household import NURSE, _load, home
from .test_ha_setup import make_entry


@pytest.fixture(autouse=True)
def quick_waits():
    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.3), patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.1), \
            patch.object(coordinator_module, "API_PAUSE", 0):
        yield


def named(fake_nuki, part: str) -> list[dict]:
    return [a for a in fake_nuki.auths if part in (a.get("name") or "")]


def puts(fake_nuki, part: str) -> int:
    return len([p for p in fake_nuki.puts if part in (p.get("name") or "")])


async def cycle(hass: HomeAssistant, main) -> None:
    await main.async_refresh()
    await hass.async_block_till_done()


async def test_guest_code_after_an_ambiguous_error_is_pending_then_found_without_duplicate(
    hass: HomeAssistant, fake_nuki, fake_calendars, caplog,
) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now + timedelta(days=1), now + timedelta(days=3))]
    created = async_capture_events(hass, EVENT_CODE_CREATED)
    fake_nuki.put_ambiguous = 503  # Nuki accepte l'écriture mais répond 503 (passerelle)
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    main = main_of(entry)
    assert puts(fake_nuki, "VOY-") == 1 and named(fake_nuki, "VOY-") == []  # pas encore visible
    assert any(k.endswith(next(iter(p["name"] for p in fake_nuki.puts))) for k in main._stored["pending"])
    assert created == [] and "outcome unknown" in caplog.text
    await cycle(hass, main)
    assert puts(fake_nuki, "VOY-") == 1  # en attente : jamais renvoyée à l'aveugle
    fake_nuki.deliver()  # Nuki applique la création (≈ 16 s en réel)
    await cycle(hass, main)
    await cycle(hass, main)
    assert puts(fake_nuki, "VOY-") == 1 and len(named(fake_nuki, "VOY-")) == 1
    assert not main._stored["pending"]  # retrouvé par son nom : plus en attente
    leaks = [r.getMessage() for r in caplog.records if r.name.startswith("custom_components.nuki_accesxa")
             for p in fake_nuki.puts if str(p["code"]) in r.getMessage()]
    assert not leaks, leaks[:3]  # le code n'est jamais journalisé


async def test_guest_code_already_listed_after_the_error_is_not_sent_again(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now + timedelta(days=1), now + timedelta(days=3))]
    created = async_capture_events(hass, EVENT_CODE_CREATED)
    fake_nuki.put_ambiguous, fake_nuki.put_ambiguous_visible = 504, True
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    assert puts(fake_nuki, "VOY-") == 1 and len(named(fake_nuki, "VOY-")) == 1 and len(created) == 1
    assert not main_of(entry)._stored["pending"]


async def test_profile_code_after_an_ambiguous_error_is_not_duplicated(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.put_ambiguous = 502
    entry = make_entry([home(profiles=[NURSE])])
    await _load(hass, entry)
    main = main_of(entry)
    assert puts(fake_nuki, "INF-") == 1 and named(fake_nuki, "INF-") == []
    await cycle(hass, main)
    assert puts(fake_nuki, "INF-") == 1
    fake_nuki.deliver()
    await cycle(hass, main)
    assert puts(fake_nuki, "INF-") == 1 and len(named(fake_nuki, "INF-")) == 1


async def test_cleaner_code_after_an_ambiguous_error_is_not_duplicated(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [
        event(now - timedelta(days=4), now - timedelta(hours=1)),
        event(now + timedelta(days=2), now + timedelta(days=5)),
    ]
    entry = make_entry([rental_with_cleaner()])
    await _load(hass, entry)
    main = main_of(entry)
    await cycle(hass, main)
    assert len(cleaner_auths(fake_nuki)) == 1
    name = cleaner_auths(fake_nuki)[0]["name"]
    fake_nuki.delete_outside(name)  # supprimé dans l'appli Nuki : l'intégration le recrée…
    fake_nuki.put_ambiguous = 503  # … mais la réponse est ambiguë
    before = puts(fake_nuki, "MSJ-")
    await cycle(hass, main)
    assert puts(fake_nuki, "MSJ-") == before + 1 and cleaner_auths(fake_nuki) == []
    await cycle(hass, main)
    assert puts(fake_nuki, "MSJ-") == before + 1  # en attente
    fake_nuki.deliver()
    await cycle(hass, main)
    assert len(cleaner_auths(fake_nuki)) == 1 and puts(fake_nuki, "MSJ-") == before + 1
