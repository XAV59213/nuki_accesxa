"""Branches rares des modules purs (API Nuki, validation des réglages, textes d'accueil, tentatives invalides)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import aiohttp
import pytest
from aiohttp import web

from custom_components.nuki_accesxa import api as api_mod
from custom_components.nuki_accesxa.alerts import attempt_record, merge_attempts
from custom_components.nuki_accesxa.api import (
    NukiApi,
    NukiApiError,
    NukiApiForbiddenError,
    NukiApiLockedError,
    _safe_error_detail,
)
from custom_components.nuki_accesxa.lockcfg import ADVANCED_FIELDS, ConfigValidationError, validate
from custom_components.nuki_accesxa.welcome import fmt_date, fmt_time

TOKEN = "SECRET-TOKEN-123"


@pytest.fixture
async def scripted():
    """Faux serveur Nuki : ``replies[(méthode, chemin)]`` = liste de (statut, corps) consommée dans l'ordre."""
    replies: dict[tuple[str, str], list[tuple[int, bytes]]] = {}
    seen: list[tuple[str, str, bytes]] = []

    async def handler(request: web.Request) -> web.Response:
        seen.append((request.method, request.path_qs, await request.read()))
        queue = replies.get((request.method, request.path), [(204, b"")])
        status, body = queue.pop(0) if len(queue) > 1 else queue[0]
        return web.Response(status=status, body=body)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
    yield f"http://127.0.0.1:{port}", replies, seen
    await runner.cleanup()


def test_error_detail_ignores_unreadable_bodies() -> None:
    assert _safe_error_detail(b"<html>") == ""
    assert _safe_error_detail(b"[1, 2]") == ""
    assert _safe_error_detail(json.dumps({"message": " oups "}).encode()) == "oups"


async def test_retries_then_gives_up_on_server_errors(scripted, monkeypatch) -> None:
    base, replies, seen = scripted
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr(api_mod.asyncio, "sleep", fake_sleep)
    replies[("GET", "/smartlock")] = [(503, b""), (200, b"[]")]
    async with aiohttp.ClientSession() as s:
        assert await NukiApi(s, TOKEN, base).async_get_smartlocks() == []
    assert sleeps == [2] and len(seen) == 2


async def test_status_codes_map_to_specific_errors(scripted) -> None:
    base, replies, _ = scripted
    replies[("GET", "/smartlock")] = [(403, b"")]
    replies[("POST", "/smartlock/7/action")] = [(423, json.dumps({"message": "busy"}).encode())]
    replies[("GET", "/account")] = [(200, b"pas du json")]
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        with pytest.raises(NukiApiForbiddenError):
            await api.async_get_smartlocks()
        with pytest.raises(NukiApiLockedError):
            await api.async_lock_action(7, "unlock")
        with pytest.raises(NukiApiError, match="invalid JSON"):
            await api.async_get_account()


async def test_paged_auths_notifications_and_log_without_cursor(scripted) -> None:
    base, replies, seen = scripted
    replies[("GET", "/smartlock/auth/paged")] = [(200, b'{"results": []}')]
    replies[("GET", "/notification")] = [(200, b'[{"id": "n1"}]')]
    replies[("PUT", "/notification")] = [(200, b'{"id": "n2"}')]
    replies[("GET", "/smartlock/7/log")] = [(200, json.dumps([{"state": 1}] * 50).encode())]  # 50 entrées sans ``id``
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        assert await api.async_get_auths_paged(types="13") == {"results": []}
        assert await api.async_get_notifications() == [{"id": "n1"}]
        assert await api.async_create_webhook("https://exemple.test/hook", "secret-factice", smartlock_id=7) == {"id": "n2"}
        await api.async_create_webhook("https://exemple.test/hook", "secret-factice")
        await api.async_delete_notification("n1")
        assert len(await api.async_get_logs(7)) == 50
    paged = next(p for m, p, _ in seen if p.startswith("/smartlock/auth/paged"))
    assert "types=13" in paged and "page=0" in paged
    first = json.loads(next(b for m, p, b in seen if m == "PUT"))
    assert first["settings"][0]["smartlockId"] == 7 and first["os"] == 2
    assert ("DELETE", "/notification/n1", b"") in seen
    assert len([1 for m, p, _ in seen if p.startswith("/smartlock/7/log")]) == 1  # pas de page suivante sans curseur


def test_validate_rejects_wrong_types_and_ranges() -> None:
    with pytest.raises(ConfigValidationError, match="integer"):
        validate({"autoLockTimeout": "30"}, ADVANCED_FIELDS)
    with pytest.raises(ConfigValidationError, match="integer"):
        validate({"autoLockTimeout": True}, ADVANCED_FIELDS)
    with pytest.raises(ConfigValidationError, match="hors plage"):
        validate({"autoLockTimeout": 1}, ADVANCED_FIELDS)
    fields: dict[str, Any] = {"label": (str, 2, 5)}
    assert validate({"label": "ab"}, fields) == {"label": "ab"}
    for bad in (7, "a", "abcdefg"):
        with pytest.raises(ConfigValidationError, match="text of"):
            validate({"label": bad}, fields)


def test_welcome_formats_per_language() -> None:
    moment = datetime(2026, 12, 14, 15, 30)
    assert fmt_date("de", moment).startswith("Montag, 14.")
    assert fmt_time("de", moment) == "15:30 Uhr"
    assert fmt_time("it", moment) == "15:30" and fmt_time("nl", moment) == "15:30"
    assert fmt_time("fr", moment.replace(minute=0)) == "15h"
    assert fmt_time("en", moment) == "3:30 PM"


def test_attempts_ignore_naive_dates_and_bad_entries() -> None:
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    naive = {"state": 224, "date": "2026-12-14T11:00:00"}
    record = attempt_record(naive)
    assert record is not None and record["date"].endswith("+00:00")
    assert attempt_record({"state": 1, "date": "2026-12-14T11:00:00Z"}) is None  # pas une tentative invalide
    old_ts = int((now - timedelta(days=400)).timestamp())
    kept = merge_attempts(
        [{"ts": "x", "method": "code"}, {"ts": old_ts, "method": "code"}, {"ts": record["ts"], "method": "code"}],
        [naive], now)
    assert [a["ts"] for a in kept] == [record["ts"]]  # illisible et trop ancien écartés, doublon fusionné


# ---------------------------------------------------------------- activité
def test_activity_edge_cases() -> None:
    from custom_components.nuki_accesxa.activity import (
        PollSettings, classify, near_arrival, next_interval, utc,
    )
    from custom_components.nuki_accesxa.codes import reservation_key
    from custom_components.nuki_accesxa.ical import Reservation

    assert classify({"id": "a", "date": "pas une date"}, {}, "NA-") is None
    assert classify({"id": "", "date": "2026-12-14T10:00:00.000Z"}, {}, "NA-") is None
    err = classify({"id": "a", "date": "2026-12-14T10:00:00.000Z", "action": 999, "trigger": 253, "state": 225}, {}, "NA-")
    assert err is not None and err.category == "keypad_error" and "keypad_error" in repr(err)
    unknown = classify({"id": "b", "date": "2026-12-14T10:00:00.000Z", "action": 1, "trigger": 1, "authId": "zz"}, {}, "NA-")
    assert unknown is not None and unknown.actor_type == "unknown"

    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    res = Reservation("r1", now, now + timedelta(days=2), "Séjour", "")
    p = PollSettings()
    assert near_arrival(now, [res], set(), "p", p) is True
    assert near_arrival(now, [res], {reservation_key("p", "r1")}, "p", p) is False  # arrivée déjà constatée

    assert next_interval(timedelta(minutes=5), 0) == timedelta(minutes=5)
    assert next_interval(timedelta(minutes=5), 2) == timedelta(minutes=20)
    assert next_interval(timedelta(minutes=5), 9) == timedelta(minutes=30)  # plafonné
    assert utc(datetime(2026, 12, 14, 12, 0, tzinfo=timezone(timedelta(hours=1)))).hour == 11


# ------------------------------------------------------------ autorisations
def test_authorization_validation_errors() -> None:
    from custom_components.nuki_accesxa.authz import AuthzError, build_update_payload, weekdays_mask

    for bad in ({"allowedFromDate": 5}, {"allowedUntilDate": "demain"}, {"enabled": "oui"}, {"allowedWeekDays": 200},
                {"allowedWeekDays": True}, {"couleur": "bleu"}, {"name": ""}, {"name": "x" * 99}, {}):
        with pytest.raises(AuthzError):
            build_update_payload(bad)
    with pytest.raises(AuthzError):
        weekdays_mask(["mon", "someday"])


# ------------------------------------------------- M1 : création jamais rejouée à l'aveugle
async def test_creation_is_never_retried_and_reread_after_an_ambiguous_error(scripted, monkeypatch) -> None:
    from custom_components.nuki_accesxa.api import NukiApiCreateUncertainError

    base, replies, seen = scripted

    async def no_sleep(seconds: float) -> None:
        return None

    monkeypatch.setattr(api_mod.asyncio, "sleep", no_sleep)
    listed = json.dumps([{"id": "a1", "type": 13, "name": "NA-VOY-1a2b3c4d"}]).encode()
    replies[("PUT", "/smartlock/auth")] = [(503, b""), (204, b"")]
    replies[("GET", "/smartlock/7/auth")] = [(200, listed)]
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_create_keypad_code(7, name="NA-VOY-1a2b3c4d", code=135791, allowed_from=None, allowed_until=None)
        assert [m for m, _, _ in seen] == ["PUT", "GET"]  # un seul PUT, puis relecture : déjà listé, pas de doublon
        seen.clear()
        replies[("PUT", "/smartlock/auth")] = [(502, b""), (204, b"")]
        with pytest.raises(NukiApiCreateUncertainError) as err:
            await api.async_create_keypad_code(7, name="NA-VOY-99999999", code=135791, allowed_from=None, allowed_until=None)
        assert err.value.status == 502 and [m for m, _, _ in seen] == ["PUT", "GET"]
        seen.clear()
        replies[("PUT", "/smartlock/auth")] = [(400, b'{"message": "bad code"}')]
        with pytest.raises(NukiApiError) as err:
            await api.async_create_keypad_code(7, name="NA-VOY-99999999", code=135791, allowed_from=None, allowed_until=None)
        assert type(err.value) is NukiApiError and [m for m, _, _ in seen] == ["PUT"]  # refus clair : ni relecture ni rejeu
        seen.clear()
        replies[("DELETE", "/smartlock/7/auth/a1")] = [(503, b""), (204, b"")]
        await api.async_delete_auth(7, "a1")
        assert [m for m, _, _ in seen] == ["DELETE", "DELETE"]  # DELETE (idempotent) : rejoué


async def test_creation_timeout_rereads_and_a_failed_reread_is_uncertain(monkeypatch) -> None:
    from custom_components.nuki_accesxa.api import NukiApiConnectionError, NukiApiCreateUncertainError

    calls: list[tuple[str, str]] = []

    async def fake_request(self, method, path, **kwargs):
        calls.append((method, path))
        if method == "PUT":
            assert kwargs.get("retry") is False
            raise NukiApiConnectionError(None, "timeout")
        raise NukiApiConnectionError(None, "still offline")

    monkeypatch.setattr(NukiApi, "_request", fake_request)
    api = NukiApi(None, TOKEN)  # type: ignore[arg-type]
    with pytest.raises(NukiApiCreateUncertainError) as err:
        await api.async_create_keypad_code(7, name="NA-VOY-1a2b3c4d", code=135791, allowed_from=None, allowed_until=None)
    assert err.value.status is None and calls == [("PUT", "/smartlock/auth"), ("GET", "/smartlock/7/auth")]
