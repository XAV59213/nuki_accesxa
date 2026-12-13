"""Plateformes et temps réel avec un vrai Home Assistant : serrure, Opener, webhooks, entités ajoutées à chaud.

Faux serveur Nuki uniquement : les actions sont enregistrées dans ``fake_nuki.actions``, aucune serrure réelle n'est pilotée.
"""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nuki_accesxa import lock_coordinator as lock_coordinator_module
from custom_components.nuki_accesxa.api import NukiApiAuthError, NukiApiError
from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.webhook import SIGNATURE_HEADER, sign

from .conftest import LOCK_ID
from .test_ha_household import _load
from .test_ha_setup import make_entry

LOCK = str(LOCK_ID)


@pytest.fixture(autouse=True)
def no_confirm_wait():
    with patch.object(lock_coordinator_module, "CONFIRM_DELAYS", (0, 0)):
        yield


def with_options(**options) -> MockConfigEntry:
    base = make_entry()
    return MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, title=base.title, data=dict(base.data), options={**base.options, **options})


def eid(hass: HomeAssistant, domain: str, uid: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, uid)


# ============================================================================ serrure
async def test_lock_entity_actions_and_states(hass: HomeAssistant, fake_nuki) -> None:
    entry = with_options(enable_lock_entity=True)
    await _load(hass, entry)
    lock = eid(hass, "lock", f"lock_{LOCK}_lock")
    assert lock and hass.states.get(lock).state == "locked"
    await hass.services.async_call("lock", "unlock", {"entity_id": lock}, blocking=True)
    await hass.async_block_till_done()
    assert fake_nuki.actions == [1]
    await hass.services.async_call("lock", "lock", {"entity_id": lock}, blocking=True)
    await hass.services.async_call("lock", "open", {"entity_id": lock}, blocking=True)
    await hass.async_block_till_done()
    assert fake_nuki.actions == [1, 2, 3]
    fake_nuki.action_error = 503
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("lock", "lock", {"entity_id": lock}, blocking=True)
    assert err.value.translation_key == "action_failed"


@pytest.mark.parametrize(("state", "expected"), [(3, "unlocked"), (5, "open"), (4, "locking"), (254, "jammed"), (99, None)])
async def test_lock_entity_state_mapping(hass: HomeAssistant, fake_nuki, state, expected) -> None:
    fake_nuki.lock_state = state
    entry = with_options(enable_lock_entity=True)
    await _load(hass, entry)
    lock = eid(hass, "lock", f"lock_{LOCK}_lock")
    value = hass.states.get(lock).state
    assert value == expected if expected else value in ("unknown", "unavailable")


async def test_lock_entity_is_optional(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, make_entry())
    assert eid(hass, "lock", f"lock_{LOCK}_lock") is None


# ============================================================================ Opener
async def test_opener_switches_and_strike_button(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.device_type = 2
    fake_nuki.extra = {"openerAdvancedConfig": {}}
    entry = with_options(enable_opener_actions=True, enable_lock_entity=True)
    await _load(hass, entry)
    assert eid(hass, "lock", f"lock_{LOCK}_lock") is None  # un Opener n'est pas une serrure
    rto = eid(hass, "switch", f"lock_{LOCK}_opener_ring_to_open")
    cm = eid(hass, "switch", f"lock_{LOCK}_opener_continuous_mode")
    strike = eid(hass, "button", f"lock_{LOCK}_opener_electric_strike")
    assert rto and cm and strike
    await hass.services.async_call("switch", "turn_on", {"entity_id": rto}, blocking=True)
    assert hass.states.get(rto).state == "on"  # état optimiste avant relecture
    await hass.services.async_call("switch", "turn_off", {"entity_id": rto}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": cm}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": cm}, blocking=True)
    await hass.services.async_call("button", "press", {"entity_id": strike}, blocking=True)
    await hass.async_block_till_done()
    assert len(fake_nuki.actions) == 5
    fake_nuki.action_error = 500
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("switch", "turn_on", {"entity_id": cm}, blocking=True)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("button", "press", {"entity_id": strike}, blocking=True)


async def test_opener_action_refused_on_a_lock(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, make_entry())
    with pytest.raises(ValueError):
        await entry_locks(hass).async_opener_action(LOCK, "activate_rto")


def entry_locks(hass: HomeAssistant):
    return hass.config_entries.async_entries(DOMAIN)[0].runtime_data.locks


# ============================================================================ Nuki injoignable au démarrage
async def test_setup_retries_when_nuki_is_unreachable(hass: HomeAssistant, fake_nuki) -> None:
    from homeassistant.config_entries import ConfigEntryState

    fake_nuki.offline = True
    entry = with_options(enable_lock_entity=True)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    fake_nuki.offline = False
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert eid(hass, "lock", f"lock_{LOCK}_lock")


# ============================================================================ webhooks (temps réel)
async def test_webhook_manual_secret_accepts_signed_messages_only(hass: HomeAssistant, fake_nuki, hass_client_no_auth) -> None:
    entry = with_options(webhook_enabled=True, webhook_secret="  s3cret  ")
    await _load(hass, entry)
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    assert main.webhook.status == "manual"
    ha_id = main._stored["webhook"]["ha_id"]
    client = await hass_client_no_auth()
    body = json.dumps({"feature": "DEVICE_STATUS", "smartlockId": LOCK_ID,
                       "state": {"state": 3, "doorState": 2, "batteryCritical": False}}).encode()
    bad = await client.post(f"/api/webhook/{ha_id}", data=body, headers={SIGNATURE_HEADER: "0" * 64})
    assert bad.status == 401 and main.webhook.rejected == 1
    ok = await client.post(f"/api/webhook/{ha_id}", data=body, headers={SIGNATURE_HEADER: sign(body, "s3cret")})
    assert ok.status == 200 and main.webhook.received == 1
    await hass.async_block_till_done()
    assert locks.data[LOCK].snapshot["lock_state"] == "unlocked"  # appliqué sans appel API
    junk = b"not json"
    assert (await client.post(f"/api/webhook/{ha_id}", data=junk, headers={SIGNATURE_HEADER: sign(junk, "s3cret")})).status == 400
    for feature in ("DEVICE_AUTHS", "DEVICE_LOGS"):
        msg = json.dumps({"feature": feature, "smartlockId": LOCK_ID}).encode()
        assert (await client.post(f"/api/webhook/{ha_id}", data=msg, headers={SIGNATURE_HEADER: sign(msg, "s3cret")})).status == 200
    big = b"x" * (300 * 1024)
    assert (await client.post(f"/api/webhook/{ha_id}", data=big, headers={SIGNATURE_HEADER: "a"})).status == 413
    await hass.async_block_till_done()
    assert main.webhook.as_dict()["received"] == 3 and "secret" not in json.dumps(main.webhook.as_dict())


async def test_webhook_without_public_url(hass: HomeAssistant, fake_nuki) -> None:
    entry = with_options(webhook_enabled=True)
    await _load(hass, entry)
    assert entry.runtime_data.main.webhook.status == "no_url"


async def test_webhook_registration_and_reuse_then_forget(hass: HomeAssistant, fake_nuki) -> None:
    await hass.config.async_update(external_url="https://ha.example.org")
    fake_nuki.webhook_reply = {"id": 77, "secret": "nuki-secret"}
    entry = with_options(webhook_enabled=True)
    await _load(hass, entry)
    main = entry.runtime_data.main
    assert main.webhook.status == "registered" and main.webhook.url_kind == "external"
    assert ("PUT", "/api/decentralWebhook") in fake_nuki.calls
    # rechargement : même URL, enregistrement réutilisé sans nouvel appel
    puts = fake_nuki.calls.count(("PUT", "/api/decentralWebhook"))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert fake_nuki.calls.count(("PUT", "/api/decentralWebhook")) == puts
    assert entry.runtime_data.main.webhook.status == "registered"
    # option coupée : l'enregistrement Nuki est retiré
    hass.config_entries.async_update_entry(entry, options={**entry.options, "webhook_enabled": False})
    await hass.async_block_till_done()
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert ("DELETE", "/api/decentralWebhook/77") in fake_nuki.calls
    assert entry.runtime_data.main._stored.get("webhook") == {}


@pytest.mark.parametrize(("error", "status"), [
    (NukiApiAuthError(401, "no scope"), "not_authorized"),
    (NukiApiError(500, "boom"), "error"),
    (None, "error"),  # réponse sans secret
])
async def test_webhook_registration_failures(hass: HomeAssistant, fake_nuki, error, status) -> None:
    await hass.config.async_update(external_url="https://ha.example.org")
    fake_nuki.webhook_error = error
    fake_nuki.webhook_reply = {"id": 5}
    entry = with_options(webhook_enabled=True)
    await _load(hass, entry)
    assert entry.runtime_data.main.webhook.status == status


async def test_webhook_removed_with_the_entry(hass: HomeAssistant, fake_nuki) -> None:
    await hass.config.async_update(external_url="https://ha.example.org")
    fake_nuki.webhook_reply = {"id": 9, "secret": "x"}
    entry = with_options(webhook_enabled=True)
    await _load(hass, entry)
    await entry.runtime_data.main.async_save()
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert ("DELETE", "/api/decentralWebhook/9") in fake_nuki.calls
