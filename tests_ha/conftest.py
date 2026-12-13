"""Banc de test Home Assistant complet (pytest-homeassistant-custom-component).

Lancement : ``pip install -r requirements_test_ha.txt && python -m pytest tests_ha`` (voir CONTRIBUTING.md).
Le dossier ``tests/`` contient les tests purs (sans Home Assistant) ; celui-ci démarre un vrai ``hass``.
Aucun appel réseau : ``NukiApi._request`` est remplacé par un faux serveur Nuki en mémoire, sans jeton réel.
"""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")
pytest_plugins = ["pytest_homeassistant_custom_component"]

LOCK_ID = 1111111111
FAKE_TOKEN = "fake-test-token"


def other_smartlock(lock_id: int, name: str = "Garage test", device_type: int = 4) -> dict[str, Any]:
    """Un second appareil du compte (données fictives), non rattaché à un logement par défaut."""
    return {**smartlock(device_type=device_type), "smartlockId": lock_id, "name": name,
            "config": {"name": name, "keypad2Paired": False}}


def smartlock(state: int = 1, door: int = 2, device_type: int = 4) -> dict[str, Any]:
    """Une Smart Lock Pro avec Keypad 2 (données fictives). ``state`` : 1 verrouillée, 3 déverrouillée ; ``door`` : 2 fermée, 3 ouverte.

    ``device_type`` : type Nuki (0 = Smart Lock 1.0/2.0, 2 = Opener, 4 = Smart Lock 3.0/4e gén., 5 = 5e gén.).
    """
    return {
        "smartlockId": LOCK_ID, "name": "Porte test", "type": device_type, "authId": 1, "firmwareVersion": "5.0.0",
        "config": {"name": "Porte test", "keypad2Paired": True},
        "state": {"state": state, "batteryCritical": False, "batteryCharge": 90, "doorState": door, "keypad2BatteryCritical": False},
    }


class FakeNuki:
    """Faux serveur : répond par chemin, enregistre les écritures (aucune ne doit avoir lieu sans séjour)."""

    def __init__(self) -> None:
        self.writes: list[tuple[str, str]] = []
        self.auths: list[dict[str, Any]] = []
        self.lock_state = 1  # 1 verrouillée, 3 déverrouillée
        self.door_state = 2  # 2 fermée, 3 ouverte
        self.log: list[dict[str, Any]] = []  # journal Nuki renvoyé par GET /log
        self.actions: list[int] = []  # codes d'action envoyés au verrou (1 = unlock, 2 = lock…)
        self.calls: list[tuple[str, str]] = []  # (méthode, chemin) de chaque appel
        self.puts: list[dict[str, Any]] = []  # corps des PUT /smartlock/auth
        self.drop_puts = False  # le serveur répond 204 mais ne crée rien (panne observée en réel)
        self.put_error: int | None = None  # statut HTTP renvoyé par le PUT /smartlock/auth
        self.put_ambiguous: int | None = None  # PUT /smartlock/auth : statut 5xx renvoyé APRÈS avoir accepté l'écriture (une fois)
        self.put_ambiguous_visible = False  # l'écriture « ambiguë » est déjà listée à la relecture (sinon : en attente de ``deliver()``)
        self.hold: bool = False  # 204 asynchrone : PUT / POST acceptés (204) mais appliqués seulement par ``deliver()`` (≈ 16 s en réel)
        self.held: list[tuple[str, dict[str, Any]]] = []  # écritures en attente de ``deliver()``
        self.update_log: list[dict[str, Any]] = []  # corps des POST /smartlock/{id}/auth/{authId}
        self.put_errors: list[tuple[int, int]] = []  # (code PIN refusé, statut) : le PUT échoue tant que ce code est envoyé
        self.drop_deletes = False  # DELETE répond 204 mais l'autorisation reste listée (bug serveur Nuki signalé fin 2026)
        self.device_type = 4  # type d'appareil renvoyé par GET /smartlock (limite de codes Keypad)
        self.action_error: int | None = None  # statut HTTP renvoyé par POST /smartlock/{id}/action
        self.webhook_reply: dict[str, Any] | None = None  # réponse de PUT /api/decentralWebhook
        self.webhook_error: Exception | None = None  # exception levée par PUT /api/decentralWebhook
        self.offline = False  # GET /smartlock… : Nuki injoignable (NukiApiConnectionError)
        self.other_locks: list[dict[str, Any]] = []  # autres appareils du compte Nuki (dict complets, ``smartlockId`` obligatoire)
        self.extra: dict[str, Any] = {}  # champs ajoutés à la serrure (ex. {"serverState": 0, "advancedConfig": {...}})

    def _apply_put(self, payload: dict[str, Any]) -> None:
        self.auths.append({
            "id": f"{len(self.auths) + 1:024x}", "authId": 100 + len(self.auths), "type": 13, "enabled": True,
            "name": payload.get("name"), "code": payload.get("code"), "lockCount": 0,
            "allowedFromDate": payload.get("allowedFromDate"), "allowedUntilDate": payload.get("allowedUntilDate"),
        })

    def _apply_update(self, auth_id: str, payload: dict[str, Any]) -> None:
        for a in self.auths:
            if a["id"] == auth_id:
                a.update({k: v for k, v in payload.items() if k in ("enabled", "name", "allowedFromDate", "allowedUntilDate")})

    def deliver(self) -> int:
        """Applique les écritures asynchrones en attente (le 204 de Nuki est suivi de l'application réelle)."""
        done = 0
        for kind, payload in self.held:
            if kind == "put":
                self._apply_put(payload)
            else:
                self._apply_update(payload["_auth_id"], {k: v for k, v in payload.items() if k != "_auth_id"})
            done += 1
        self.held.clear()
        return done

    def delete_outside(self, name: str) -> None:
        """Supprime une autorisation « depuis l'appli Nuki » (sans passer par l'intégration)."""
        self.auths = [a for a in self.auths if a.get("name") != name]

    def auth_named(self, name: str) -> dict[str, Any] | None:
        return next((a for a in self.auths if a.get("name") == name), None)

    def _lock(self) -> dict[str, Any]:
        return {**smartlock(self.lock_state, self.door_state, self.device_type), **self.extra}

    async def request(self, method: str, path: str, *args: Any, **kwargs: Any) -> Any:
        self.calls.append((method, path))
        if self.offline and path.startswith("/smartlock"):
            from custom_components.nuki_accesxa.api import NukiApiConnectionError
            raise NukiApiConnectionError(None, "offline")
        if method != "GET":
            self.writes.append((method, path))
            if method == "PUT" and path == "/smartlock/auth":  # le faux serveur applique tout de suite l'écriture
                payload = kwargs.get("payload") or {}
                self.puts.append(dict(payload))
                if self.put_error:
                    from custom_components.nuki_accesxa.api import NukiApiError
                    raise NukiApiError(self.put_error, "boom")
                if self.put_ambiguous:
                    from custom_components.nuki_accesxa.api import NukiApiError
                    status, self.put_ambiguous = self.put_ambiguous, None
                    if self.put_ambiguous_visible:
                        self._apply_put(payload)
                    else:
                        self.held.append(("put", dict(payload)))
                    raise NukiApiError(status, "gateway timeout")
                for refused, status in self.put_errors:
                    if payload.get("code") == refused:
                        from custom_components.nuki_accesxa.api import NukiApiError
                        raise NukiApiError(status, "code refused")
                if self.drop_puts:
                    return None
                if self.hold:
                    self.held.append(("put", dict(payload)))
                    return None
                self._apply_put(payload)
            elif method == "DELETE":
                if not self.drop_deletes:
                    self.auths = [a for a in self.auths if not path.endswith(f"/{a['id']}")]
            elif method == "POST" and path.endswith("/action"):
                if self.action_error:
                    from custom_components.nuki_accesxa.api import NukiApiError
                    raise NukiApiError(self.action_error, "action refused")
                self.actions.append((kwargs.get("payload") or {}).get("action"))
            elif method == "PUT" and path == "/api/decentralWebhook":
                if self.webhook_error is not None:
                    raise self.webhook_error
                return self.webhook_reply
            elif method == "POST" and "/auth/" in path:  # mise à jour d'une autorisation (ex. enabled)
                auth_id = path.rsplit("/", 1)[-1]
                body = dict(kwargs.get("payload") or {})
                self.update_log.append({"auth_id": auth_id, **body})
                if self.hold:
                    self.held.append(("post", {"_auth_id": auth_id, **body}))
                else:
                    self._apply_update(auth_id, body)
            return None
        if path == "/smartlock":
            return [self._lock(), *self.other_locks]
        for other in self.other_locks:
            if path == f"/smartlock/{other['smartlockId']}":
                return other
        if path.startswith(f"/smartlock/{LOCK_ID}/auth"):
            return list(self.auths)
        if path.startswith(f"/smartlock/{LOCK_ID}/log"):
            params = kwargs.get("params") or {}
            items = list(self.log)
            from_date = params.get("fromDate")
            if from_date:
                items = [e for e in items if not e.get("date") or e["date"] >= from_date]
            items.sort(key=lambda e: e.get("date") or "", reverse=True)
            after = params.get("id")
            if after:
                ids = [str(e.get("id")) for e in items]
                try:
                    items = items[ids.index(str(after)) + 1 :]
                except ValueError:
                    pass
            limit = int(params.get("limit") or 50)
            return items[:limit]
        if path.startswith(f"/smartlock/{LOCK_ID}"):
            return self._lock()
        if path.startswith("/account"):
            return []
        return [] if path.endswith("s") else {}


@pytest.fixture
def fake_nuki():
    server = FakeNuki()
    with patch("custom_components.nuki_accesxa.api.NukiApi._request", new=server.request):
        yield server


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


ICS_TEXT = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
    "BEGIN:VEVENT\r\nDTSTART;VALUE=DATE:20261220\r\nDTEND;VALUE=DATE:20261225\r\nSUMMARY:Reserved\r\nUID:a1@test\r\nEND:VEVENT\r\n"
    "BEGIN:VEVENT\r\nDTSTART;VALUE=DATE:20270105\r\nDTEND;VALUE=DATE:20270108\r\nSUMMARY:Reserved\r\nUID:a2@test\r\nEND:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)


class FakeCalendars:
    """Faux service ``calendar.get_events`` : les événements sont modifiables d'un test à l'autre."""

    def __init__(self) -> None:
        self.events: dict[str, list[dict[str, Any]]] = {}
        self.calls = 0

    async def handler(self, call: Any) -> dict[str, Any]:
        from homeassistant.exceptions import HomeAssistantError

        self.calls += 1
        out: dict[str, Any] = {}
        for entity_id in call.data["entity_id"] if isinstance(call.data["entity_id"], list) else [call.data["entity_id"]]:
            if entity_id not in self.events:
                raise HomeAssistantError(f"Entity {entity_id} not found")
            out[entity_id] = {"events": self.events[entity_id]}
        return out


@pytest.fixture
async def fake_calendars(hass):
    from homeassistant.core import SupportsResponse
    from homeassistant.setup import async_setup_component

    # Le composant « calendar » (chargé par la plateforme de l'intégration) enregistre son propre get_events :
    # on l'installe d'abord, puis on le remplace par le faux service.
    assert await async_setup_component(hass, "calendar", {})
    cal = FakeCalendars()
    hass.services.async_register("calendar", "get_events", cal.handler, supports_response=SupportsResponse.ONLY)
    return cal


class Clock:
    """Avance l'horloge de Home Assistant (``dt_util.utcnow``) sans figer la boucle asyncio (les ``sleep`` restent réels)."""

    def __init__(self) -> None:
        from datetime import timedelta

        self.offset = timedelta(0)

    def advance(self, delta: Any) -> None:
        self.offset += delta


@pytest.fixture
def clock():
    from homeassistant.util import dt as dt_util

    c, real = Clock(), dt_util.utcnow
    with patch("homeassistant.util.dt.utcnow", side_effect=lambda: real() + c.offset):
        yield c


async def async_wait_initial_sync(hass, entry) -> None:
    """Attend le cycle de fond lancé au setup (tâche background, ignorée par ``async_block_till_done``)."""
    await hass.async_block_till_done()
    tasks = [task for task in getattr(entry, "_background_tasks", ())
             if getattr(task, "get_name", lambda: "")().endswith("_initial_sync")]
    if tasks:
        await asyncio.gather(*tasks)
    elif (runtime := getattr(entry, "runtime_data", None)) is not None:
        await runtime.main.async_refresh()
        await runtime.locks.async_refresh()
    await hass.async_block_till_done()


def device_by_identifier(hass, identifier: tuple[str, str], entry) -> Any:
    """Retrouve un appareil : API récente (HA ≥ 2026.10) ou ancienne selon la version."""
    from homeassistant.helpers import device_registry as dr

    reg = dr.async_get(hass)
    new = getattr(reg, "async_get_device_by_identifier", None)
    if new is not None:
        return new(identifier, entry.entry_id)
    return reg.async_get_device(identifiers={identifier})
