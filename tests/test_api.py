import json
import pytest
import aiohttp
from aiohttp import web
from custom_components.nuki_location.api import (
    NukiApi, NukiApiAuthError, NukiApiConnectionError, NukiApiRateLimitError, NukiApiUpgradeRequiredError,
)

TOKEN = "SECRET-TOKEN-123"


@pytest.fixture
async def server(aiohttp_server=None):
    seen = []

    async def handler(request: web.Request):
        seen.append((request.method, request.path, request.headers.get("Authorization"),
                     await request.read()))
        mode = request.headers.get("X-Mode")
        if request.path == "/smartlock/auth" and request.method == "PUT":
            return web.Response(status=204)
        if request.path == "/smartlock":
            return web.json_response([{"smartlockId": 1, "name": "Porte"}])
        if request.path.endswith("/auth") and request.method == "GET":
            return web.json_response([{"id": "x", "type": 13, "name": "NL-abcdef01"}])
        if request.path == "/err401":
            return web.Response(status=401)
        if request.path == "/err429":
            return web.Response(status=429, headers={"Retry-After": "60"})
        if request.path == "/err426":
            return web.Response(status=426)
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


async def test_create_keypad_code_payload_and_bearer(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        assert (await api.async_get_smartlocks())[0]["smartlockId"] == 1
        await api.async_create_keypad_code(
            123, name="NL-abcdef01", code=252525,
            allowed_from="2026-12-20T15:00:00.000Z", allowed_until="2026-12-25T11:00:00.000Z")
        await api.async_delete_auth(123, "authid")
    method, path, auth, body = seen[1]
    assert (method, path, auth) == ("PUT", "/smartlock/auth", f"Bearer {TOKEN}")
    payload = json.loads(body)
    assert payload["type"] == 13 and payload["smartlockIds"] == [123] and payload["code"] == 252525
    assert payload["allowedFromDate"].endswith("Z")
    assert seen[2][:2] == ("DELETE", "/smartlock/123/auth/authid")


async def test_error_mapping_never_leaks_token(server):
    base, _ = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        with pytest.raises(NukiApiAuthError) as e1:
            await api._request("GET", "/err401")
        with pytest.raises(NukiApiRateLimitError) as e2:
            await api._request("GET", "/err429")
        with pytest.raises(NukiApiUpgradeRequiredError):
            await api._request("GET", "/err426")
    assert e2.value.retry_after == 60
    assert TOKEN not in str(e1.value) + str(e2.value)


async def test_connection_error_hides_token():
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, "http://127.0.0.1:1")
        with pytest.raises(NukiApiConnectionError) as e:
            await api.async_get_smartlocks()
    assert TOKEN not in str(e.value) and TOKEN not in repr(e.value)
