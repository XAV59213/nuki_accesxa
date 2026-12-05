"""Reproduit le comportement observé sur une Smart Lock Pro 5 + Keypad 2 (identifiants d'exemple).

PUT /smartlock/auth → 204, le code n'apparaît dans GET .../auth qu'après plusieurs
lectures (visible entre 11,4 s et 16,5 s en réel). DELETE → 204, déjà absent au
premier contrôle (~2 s). L'id à utiliser est la chaîne 24 hex, pas l'entier authId.
Le Keypad 2 se signale par config.keypad2Paired=true (keypadPaired=false).
"""

from __future__ import annotations

import json
import pytest
import aiohttp
from aiohttp import web

from custom_components.nuki_location.api import (
    NukiApi,
    NukiApiError,
    find_auth,
    is_keypad_paired,
)
from custom_components.nuki_location.rotation import used_keypad_codes

TOKEN = "SECRET-TOKEN-123"
LOCK = 18891899123
AUTH_ID = "aa11bb22cc33dd44ee55ff00"
AUTH_ID_INT = 1001  # champ authId : ne doit PAS servir dans l'URL de suppression
EXISTING = {"id": "00aabbccddeeff0011223344", "type": 13, "name": "housekeeping", "code": 345678}
CREATED_NAME = "NL-TESTabcdef01"


def _lock_payload():
    return {
        "smartlockId": LOCK,
        "type": 5,
        "serverState": 0,
        "name": "Serrure",
        "state": {"mode": 2, "state": 1, "keypadBatteryCritical": False},
        "config": {"keypadPaired": False, "keypad2Paired": True},
    }


@pytest.fixture
async def delayed_server():
    """Serveur qui retarde l'apparition et la disparition, comme Nuki Web."""
    state = {
        "created": None,
        "gets_since_put": 0,
        "gets_since_delete": 0,
        "deleted": False,
        "delete_paths": [],
        "visible_after": 3,   # 3 GET après PUT avant d'apparaître
        "gone_after": 2,      # 2 GET après DELETE avant de disparaître
    }

    async def handler(request: web.Request):
        path, method = request.path, request.method
        if path == f"/smartlock/{LOCK}" and method == "GET":
            return web.json_response(_lock_payload())
        if path == "/smartlock" and method == "GET":
            return web.json_response([_lock_payload()])
        if path == "/smartlock/auth" and method == "PUT":
            payload = await request.json()
            state["created"] = {
                "id": AUTH_ID,
                "authId": AUTH_ID_INT,
                "smartlockId": LOCK,
                "type": 13,
                "name": payload["name"],
                "enabled": True,
                "remoteAllowed": False,
                "allowedFromDate": payload["allowedFromDate"],
                "allowedUntilDate": payload["allowedUntilDate"],
                "allowedWeekDays": payload.get("allowedWeekDays", 127),
                "allowedFromTime": 0,
                "allowedUntilTime": 0,
                "lockCount": 0,
                "creationDate": "2026-12-05T06:32:31.000Z",
                "updateDate": "2026-12-05T06:32:33.034Z",
                "code": payload["code"],
            }
            state["gets_since_put"] = 0
            state["deleted"] = False
            return web.Response(status=204)
        if path == f"/smartlock/{LOCK}/auth" and method == "GET":
            items = [EXISTING]
            if state["created"] is not None and not state["deleted"]:
                state["gets_since_put"] += 1
                if state["gets_since_put"] >= state["visible_after"]:
                    items.append(state["created"])
            elif state["created"] is not None and state["deleted"]:
                state["gets_since_delete"] += 1
                if state["gets_since_delete"] < state["gone_after"]:
                    items.append(state["created"])
            return web.json_response(items)
        if method == "DELETE" and path.startswith(f"/smartlock/{LOCK}/auth/"):
            state["delete_paths"].append(path)
            suffix = path.rsplit("/", 1)[-1]
            if suffix == str(AUTH_ID_INT):
                return web.Response(status=404, text=json.dumps({"description": "not found"}))
            if suffix == AUTH_ID:
                state["deleted"] = True
                state["gets_since_delete"] = 0
                return web.Response(status=204)
            return web.Response(status=404)
        if path == "/err400":
            return web.Response(
                status=400,
                text=json.dumps({"description": "Parameter conflicts", "code": 252525}),
                content_type="application/json",
            )
        return web.Response(status=404)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}", state
    await runner.cleanup()


async def test_keypad2_paired_detected_on_get_smartlock(delayed_server):
    base, _ = delayed_server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        lock = await api.async_get_smartlock(LOCK)
    assert is_keypad_paired(lock) is True
    assert lock["config"]["keypadPaired"] is False
    assert lock["config"]["keypad2Paired"] is True


@pytest.mark.parametrize(
    "payload, expected",
    [
        ({"config": {"keypadPaired": False, "keypad2Paired": True}}, True),
        ({"config": {"keypadPaired": True, "keypad2Paired": False}}, True),
        ({"config": {"keypadPaired": False, "keypad2Paired": False}}, False),
        ({"config": {}}, False),
        ({}, False),
    ],
)
def test_is_keypad_paired_variants(payload, expected):
    assert is_keypad_paired(payload) is expected


async def test_create_is_204_then_appears_after_delay(delayed_server):
    base, state = delayed_server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        # juste après le PUT : pas encore dans la liste
        await api.async_create_keypad_code(
            LOCK, name=CREATED_NAME, code=252525,
            allowed_from="2026-12-05T06:32:20.686Z",
            allowed_until="2026-12-05T07:32:20.686Z",
        )
        immediate = await api.async_get_auths(LOCK)
        assert all(a.get("name") != CREATED_NAME for a in immediate)
        # les lectures suivantes finissent par le faire apparaître
        found = await api.async_wait_for_auth(
            LOCK, name=CREATED_NAME, present=True, timeout=1.0, interval=0.01,
        )
    assert found is not None
    assert found["id"] == AUTH_ID
    assert found["type"] == 13
    assert found["authId"] == AUTH_ID_INT
    assert found["enabled"] is True
    assert found["allowedFromDate"].endswith("Z")
    assert state["gets_since_put"] >= 3
    # l'id de suppression est la chaîne, distincte de authId
    assert find_auth([found], auth_id=AUTH_ID) is found
    assert find_auth([found], auth_id=str(AUTH_ID_INT)) is None


async def test_delete_uses_string_id_and_waits_until_gone(delayed_server):
    base, state = delayed_server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_create_keypad_code(
            LOCK, name=CREATED_NAME, code=252525,
            allowed_from="2026-12-05T06:32:20.686Z",
            allowed_until="2026-12-05T07:32:20.686Z",
        )
        appeared = await api.async_wait_for_auth(
            LOCK, name=CREATED_NAME, present=True, timeout=1.0, interval=0.01,
        )
        assert appeared is not None
        await api.async_delete_auth(LOCK, appeared["id"])
        leftover = await api.async_wait_for_auth(
            LOCK, auth_id=AUTH_ID, present=False, timeout=1.0, interval=0.01,
        )
    assert leftover is None
    assert state["delete_paths"] == [f"/smartlock/{LOCK}/auth/{AUTH_ID}"]
    assert str(AUTH_ID_INT) not in state["delete_paths"][0]


async def test_error_message_uses_description_without_pin_field(delayed_server):
    base, _ = delayed_server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        with pytest.raises(NukiApiError) as err:
            await api._request("GET", "/err400")
    assert err.value.status == 400
    assert "Parameter conflicts" in str(err.value)
    assert "252525" not in str(err.value)
    assert TOKEN not in str(err.value)


def test_used_keypad_codes_int_or_list():
    auths = [
        {"type": 13, "code": 345678},
        {"type": 13, "code": [252525, 987654]},
        {"type": 0, "code": 111111},  # pas un code Keypad
    ]
    used = used_keypad_codes(auths)
    assert used == {345678, 252525, 987654}
