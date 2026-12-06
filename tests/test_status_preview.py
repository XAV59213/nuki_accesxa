"""Page Statut, compteurs d'appels API, aperçu des séjours, appareils périmés (modules purs)."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import aiohttp
import pytest

from custom_components.nuki_accesxa.api import NukiApi, NukiApiRateLimitError
from custom_components.nuki_accesxa.apistats import ApiStats
from custom_components.nuki_accesxa.hygiene import device_is_current
from custom_components.nuki_accesxa.preview import render, summarize
from custom_components.nuki_accesxa.status import build_status, codes_level, error_kind

import test_api
from test_api import TOKEN

server = test_api.server  # re-use the fake Nuki server fixture

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def stay(start_days: float, nights: int):
    start = NOW + timedelta(days=start_days)
    return SimpleNamespace(start=start, end=start + timedelta(days=nights), summary="Jane Doe", uid="x")


# ------------------------------------------------------------------ compteurs d'appels
def test_apistats_sliding_window_and_snapshot():
    s = ApiStats()
    s.record(NOW - timedelta(minutes=30), 200)
    s.record(NOW - timedelta(seconds=10), 200)
    s.record(NOW - timedelta(seconds=5), 429)
    snap = s.snapshot(NOW)
    assert (snap["per_minute"], snap["per_hour"]) == (2, 3)
    assert snap["limit_per_minute"] == 100 and snap["limit_per_hour"] == 1000
    assert snap["last_status"] == 429 and snap["rate_limited_count"] == 1 and snap["last_error"] == "HTTP 429"
    assert snap["last_ok"] == (NOW - timedelta(seconds=10)).isoformat()
    s.record(NOW, 200)
    assert s.snapshot(NOW)["last_error"] is None


def test_apistats_connection_error_has_no_status():
    s = ApiStats()
    s.record(NOW, None, error="ClientConnectionError")
    snap = s.snapshot(NOW)
    assert snap["last_status"] is None and snap["last_error"] == "ClientConnectionError" and snap["last_ok"] is None


async def test_request_records_stats_without_leaking_token(server):
    base, _ = server
    async with aiohttp.ClientSession() as session:
        api = NukiApi(session, TOKEN, base)
        await api.async_get_smartlocks()
        with pytest.raises(NukiApiRateLimitError):
            await api._request("GET", "/err429")
    snap = api.stats.snapshot(datetime.now(timezone.utc))
    assert snap["per_minute"] >= 2 and snap["rate_limited_count"] == 1
    assert TOKEN not in repr(snap)


# ------------------------------------------------------------------ statut
def test_codes_level_thresholds():
    assert [codes_level(n) for n in (0, 179, 180, 189, 190, 200)] == ["ok", "ok", "near", "near", "blocked", "blocked"]


def test_error_kind_is_a_safe_category():
    assert error_kind(None) is None
    assert error_kind("rate_limited") == "rate_limited"
    assert error_kind("nuki_500") == "api_error"
    assert error_kind("https://secret.example/cal.ics?token=abc") == "calendar"


def _status(**kw):
    base = dict(
        last_sync_main=NOW - timedelta(minutes=2), last_sync_locks=NOW - timedelta(minutes=1), interval_main_s=300,
        interval_locks_s=120, api={"rate_limited_count": 0, "last_status": 200}, locks=[{"id": "1", "codes": 12}],
        webhook=None, pending=0, errors=[], issues=[], update_ok=True,
    )
    base.update(kw)
    return build_status(NOW, **base)


def test_status_levels():
    assert _status()["level"] == "ok"
    assert _status(issues=[{"id": "x"}])["level"] == "warning"
    assert _status(locks=[{"id": "1", "codes": 185}])["level"] == "warning"
    assert _status(locks=[{"id": "1", "codes": 190}])["level"] == "error"
    assert _status(update_ok=False)["level"] == "error"
    old = _status(last_sync_main=NOW - timedelta(hours=3))
    assert old["stale"] and old["level"] == "warning"
    row = _status(locks=[{"id": "1", "codes": 185}])["locks"][0]
    assert (row["limit"], row["soft_limit"], row["level"]) == (200, 190, "near")


# ------------------------------------------------------------------ aperçu
def test_preview_counts_dates_and_never_names():
    res = [stay(-1, 3), stay(5, 2), stay(20, 7), stay(-30, 2)]  # le dernier est terminé
    s = summarize(res, NOW, limit=2)
    assert (s["total"], s["upcoming"], s["more"], s["current"]) == (4, 3, 1, True)
    assert [i["nights"] for i in s["items"]] == [3, 2]
    fr, en = render(s, "fr"), render(s, "en")
    assert "nuit(s)" in fr and "night(s)" in en and "et 1 autre" in fr and "and 1 more" in en
    assert "Jane" not in fr + en and "Doe" not in fr + en


def test_preview_empty_source():
    assert render(summarize([], NOW), "fr").startswith("Aucun séjour")
    assert render(summarize([stay(-30, 1)], NOW), "en").startswith("No upcoming")


# ------------------------------------------------------------------ appareils périmés
def test_device_is_current():
    args = ("nuki_accesxa", "e1", {"maison"}, {"111"})
    assert device_is_current({("nuki_accesxa", "maison")}, *args)
    assert device_is_current({("nuki_accesxa", "lock_111")}, *args)
    assert device_is_current({("nuki_accesxa", "account_e1")}, *args)
    assert not device_is_current({("nuki_accesxa", "ancien")}, *args)
    assert not device_is_current({("nuki_accesxa", "lock_222")}, *args)
    assert not device_is_current({("autre", "maison")}, *args)


def test_tr_accepts_a_key_placeholder():
    """Régression : ``tr(lang, "ref", key=…)`` levait un TypeError (calendrier du logement avec séjour)."""
    from custom_components.nuki_accesxa.messages import tr

    assert tr("fr", "ref", key="abc123") == "Réf. abc123"
    assert tr("en", "ref", key="abc123") == "Ref. abc123"
    assert tr("en", "unknown_message") == "unknown_message"
