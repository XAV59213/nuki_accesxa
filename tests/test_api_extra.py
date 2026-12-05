"""Appels d'écriture et de lecture ajoutés en 0.2/0.3, contre un faux serveur Nuki (aucun appel réel)."""

import json

import aiohttp
import pytest
from aiohttp import web

from custom_components.nuki_accesxa.api import NukiApi, NukiApiError

TOKEN = "SECRET-TOKEN-123"


@pytest.fixture
async def server():
    seen = []

    async def handler(request: web.Request):
        seen.append((request.method, request.path_qs, await request.read()))
        if request.path.endswith("/log"):
            if "id=p1" in request.path_qs:
                return web.json_response([{"id": "p2-0"}] * 3)
            return web.json_response([{"id": f"p1-{i}"} for i in range(49)] + [{"id": "p1"}])
        return web.Response(status=204)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}", seen
    await runner.cleanup()


async def test_lock_action_payloads(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_lock_action(7, "unlock")
        await api.async_lock_action(7, "lock", full_lock=True)
        await api.async_lock_action(7, "unlatch", force=True)
        with pytest.raises(NukiApiError):
            await api.async_lock_action(7, "explode")
    assert [m for m, _, _ in seen] == ["POST", "POST", "POST"]
    assert seen[0][1] == "/smartlock/7/action" and json.loads(seen[0][2]) == {"action": 1}
    assert json.loads(seen[1][2]) == {"action": 2, "option": 4}
    assert json.loads(seen[2][2]) == {"action": 3, "option": 2}


async def test_update_auth_sends_only_given_fields(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_update_auth(7, "abc", {"enabled": False})
    method, path, body = seen[0]
    assert (method, path) == ("POST", "/smartlock/7/auth/abc")
    assert json.loads(body) == {"enabled": False}


async def test_profile_code_creation_payload(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_create_keypad_code(
            7, name="NA-MEN-1a2b3c4d", code=135791, allowed_from=None, allowed_until=None,
            allowed_weekdays=72, allowed_from_time=540, allowed_until_time=720)
    payload = json.loads(seen[0][2])
    assert payload["name"] == "NA-MEN-1a2b3c4d" and payload["allowedWeekDays"] == 72
    assert payload["allowedFromTime"] == 540 and payload["allowedUntilTime"] == 720
    assert "allowedFromDate" not in payload and "enabled" not in payload  # pas de champ enabled à la création


async def test_log_pagination_follows_cursor(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        out = await api.async_get_logs_since(7, "2026-12-01T00:00:00.000Z")
    assert len(out) == 53
    assert "id=p1" in seen[1][1]


async def test_sync_and_config(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_sync(7)
        await api.async_update_config(7, {"ledEnabled": True})
    assert seen[0][:2] == ("POST", "/smartlock/7/sync")
    assert seen[1][0] == "POST" and seen[1][1].startswith("/smartlock/7/config")
