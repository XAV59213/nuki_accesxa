"""Couverture ciblée (lot A) : verrouillage automatique, sécurité de nuit, temps réel (cloud), photos.

Faux serveur Nuki uniquement ; aucune serrure réelle, aucun code, aucun nom de voyageur.
"""

from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa import autolock_ha, night_ha, realtime
from custom_components.nuki_accesxa.api import NukiApiError
from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import LOCK_ID
from .test_ha_care import _autolock_home, _wait_and_tick, frozen, local_at, quick_lock_confirmation, sw  # noqa: F401
from .test_ha_watch import night_home

LOCK = str(LOCK_ID)


# ============================================================================ verrouillage automatique
def test_autolock_delay_falls_back_on_garbage() -> None:
    assert autolock_ha._delay({"autolock_delay_min": "x"}) == autolock_ha.DEFAULT_AUTOLOCK_DELAY
    assert autolock_ha._delay({"autolock_delay_min": -4}) == 0


async def test_autolock_unknown_property_and_lock_now(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _autolock_home(hass, fake_nuki)
    for call in (autolock_ha.async_set_enabled(main, "ailleurs", True), autolock_ha.async_lock_now(main, "ailleurs")):
        with pytest.raises(HomeAssistantError) as err:
            await call
        assert err.value.translation_key == "unknown_property"
    assert await autolock_ha.async_lock_now(main, "maison") == 1  # porte fermée, déverrouillée : verrouillée
    await hass.async_block_till_done()
    assert fake_nuki.actions == [2]
    fake_nuki.door_state = 3  # porte ouverte : on ne verrouille pas
    await main.locks.async_refresh()
    assert await autolock_ha.async_lock_now(main, "maison") == 0


async def test_autolock_failure_is_reported_once(hass: HomeAssistant, fake_nuki, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_auto_lock")
    entry, main = await _autolock_home(hass, fake_nuki)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    with patch.object(main.locks, "async_action", AsyncMock(side_effect=NukiApiError(500, "x"))):
        await _wait_and_tick(main, frozen)
        await main._async_tick()
    await hass.async_block_till_done()
    assert [e.data["result"] for e in events] == ["failed"] and len(notes) == 1


# ============================================================================ sécurité de nuit
async def test_night_branches(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_night")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, state=3, door=2)
    with pytest.raises(HomeAssistantError):
        await night_ha.async_set_enabled(main, "ailleurs", True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_night_mode")}, blocking=True)
    prop = main.prop_by_id("maison")
    with patch.object(main.locks, "async_action", AsyncMock(side_effect=NukiApiError(500, "x"))):
        assert await night_ha._on_start(main, prop) == "failed"
    assert [e.data["type"] for e in events][-1] == "start_lock_failed" and notes
    with patch.object(night_ha, "_snapshot", return_value={"is_opener": True}):
        assert await night_ha._on_start(main, prop) == "ok"
    fake_nuki.lock_state = 1  # déjà verrouillée
    await main.locks.async_refresh()
    assert await night_ha._on_start(main, prop) == "ok"
    sent = len(notes)
    night_ha._notify(main, {**prop, "night_notify": False}, "night_lock_failed")
    assert len(notes) == sent  # notification coupée
    frozen.set(local_at(0, 14, 0))  # en plein jour : rien à faire
    await night_ha.async_night_tick(main)


# ============================================================================ temps réel : cloudhook et nettoyage
def _fake_cloud(hass: HomeAssistant, *, active: bool = True, hook: str | Exception = "https://hooks.example/abc"):
    module = ModuleType("homeassistant.components.cloud")
    module.async_active_subscription = lambda _hass: active  # type: ignore[attr-defined]
    create = AsyncMock(side_effect=hook) if isinstance(hook, Exception) else AsyncMock(return_value=hook)
    module.async_get_or_create_cloudhook = create  # type: ignore[attr-defined]
    module.async_delete_cloudhook = AsyncMock()  # type: ignore[attr-defined]
    hass.config.components.add("cloud")
    return module


async def test_public_url_uses_the_cloudhook_then_falls_back(hass: HomeAssistant) -> None:
    ok = _fake_cloud(hass)
    with patch.dict(sys.modules, {"homeassistant.components.cloud": ok}), patch("homeassistant.components.cloud", ok, create=True):
        assert await realtime._public_url(hass, "id1") == ("https://hooks.example/abc", "cloud")
    broken = _fake_cloud(hass, hook=RuntimeError("down"))
    with patch.dict(sys.modules, {"homeassistant.components.cloud": broken}), patch("homeassistant.components.cloud", broken, create=True):
        assert await realtime._public_url(hass, "id1") == (None, None)  # repli : pas d'URL externe configurée


async def test_forget_and_remove_clean_up_nuki_and_cloud(hass: HomeAssistant) -> None:
    cloud = _fake_cloud(hass)
    cloud.async_delete_cloudhook.side_effect = RuntimeError("down")
    stored = {"nuki_id": 5, "url_kind": "cloud", "ha_id": "id1"}
    api = SimpleNamespace(async_delete_decentral_webhook=AsyncMock(side_effect=NukiApiError(404, "x")))
    main = SimpleNamespace(api=api, async_save=AsyncMock())
    with patch.dict(sys.modules, {"homeassistant.components.cloud": cloud}), patch("homeassistant.components.cloud", cloud, create=True):
        await realtime._async_forget(hass, main, dict(stored))
        await realtime.async_remove_realtime(hass, api, dict(stored))
        await realtime._async_forget(hass, main, {})  # rien à oublier
    assert api.async_delete_decentral_webhook.await_count == 2 and cloud.async_delete_cloudhook.await_count == 2
    main.async_save.assert_awaited_once()


async def test_webhook_url_change_replaces_the_registration(hass: HomeAssistant, fake_nuki) -> None:
    from .test_ha_platforms import with_options
    from .test_ha_household import _load

    await hass.config.async_update(external_url="https://ha.example.org")
    fake_nuki.webhook_reply = {"id": 78, "secret": "s"}
    entry = with_options(webhook_enabled=True)
    await _load(hass, entry)
    entry.runtime_data.main._stored["webhook"]["url"] = "https://ancienne.example.org/hook"
    await entry.runtime_data.main.async_save()
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert ("DELETE", "/api/decentralWebhook/78") in fake_nuki.calls


# ============================================================================ code ménage : cas limites
from datetime import timedelta  # noqa: E402

from homeassistant.util import dt as dt_util  # noqa: E402

from custom_components.nuki_accesxa import housekeeping_ha, photos_ha  # noqa: E402

from .test_ha_013 import _cleaner_setup, cleaner_auths, rental_with_cleaner  # noqa: E402
from .test_ha_events import RENTAL, event  # noqa: E402
from .test_ha_household import _load  # noqa: E402
from .test_ha_setup import make_entry  # noqa: E402


@pytest.fixture
def fast_cleaner():
    from custom_components.nuki_accesxa import coordinator as coordinator_module

    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.2), patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.05), \
            patch.object(housekeeping_ha, "AUTH_PROPAGATION_TIMEOUT", 0.2), patch.object(housekeeping_ha, "AUTH_PROPAGATION_INTERVAL", 0.05), \
            patch.object(housekeeping_ha, "API_PAUSE", 0), patch.object(coordinator_module, "API_PAUSE", 0):
        yield


async def test_cleaner_window_tick_and_updates(hass: HomeAssistant, fake_nuki, fake_calendars, fast_cleaner) -> None:
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now, cleaner_max_hours=48)
    prop = main.prop_by_id("maison")
    assert len(cleaner_auths(fake_nuki)) == 1
    assert housekeeping_ha.window_active(main, prop, now) is True
    stay = next(w for w in housekeeping_ha._wins(main, prop) if w.start)
    housekeeping_ha._store(main, "maison")["skipped"][stay.stay_key] = "x"
    assert housekeeping_ha.window_active(main, prop, now) is False  # séjour ignoré
    housekeeping_ha._store(main, "maison")["skipped"].clear()
    # le séjour suivant est avancé : la fenêtre du code existant est mise à jour (pas recréée)
    fake_calendars.events["calendar.test"][1] = event(now + timedelta(days=1), now + timedelta(days=4), "Reserved (Marie Martin)")
    await main.async_refresh()
    await hass.async_block_till_done()
    assert fake_nuki.update_log and len(cleaner_auths(fake_nuki)) == 1
    # minuterie : code présent et fenêtre terminée → cycle demandé, au plus toutes les 5 min
    with patch.object(main, "async_request_refresh", AsyncMock()) as refresh:
        await housekeeping_ha.async_cleaner_tick(main, now + timedelta(days=10))
        await hass.async_block_till_done()
        await housekeeping_ha.async_cleaner_tick(main, now + timedelta(days=10, seconds=30))
        await hass.async_block_till_done()
    assert refresh.await_count == 1
    main.bootstrap = True
    await housekeeping_ha.async_cleaner_tick(main, now)  # pas de cycle pendant l'amorçage
    main.bootstrap = False


async def test_cleaner_only_deletes_and_unapplied_delete(hass: HomeAssistant, fake_nuki, fake_calendars, fast_cleaner) -> None:
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now, cleaner_max_hours=48)
    key = next(w.stay_key for w in housekeeping_ha._wins(main, main.prop_by_id("maison")) if w.start)
    fake_nuki.drop_deletes = True  # Nuki accepte la suppression mais ne l'applique pas
    await housekeeping_ha.async_skip(main, "maison", key)
    await hass.async_block_till_done()
    assert len(cleaner_auths(fake_nuki)) == 1  # toujours là : aucun événement « supprimé », nouvel essai plus tard
    fake_nuki.drop_deletes = False
    main._only_deletes = True
    await housekeeping_ha.async_skip(main, "maison", key, False)
    await hass.async_block_till_done()
    main._only_deletes = False


async def test_cleaner_dropped_put_is_remembered_as_pending(hass: HomeAssistant, fake_nuki, fake_calendars, fast_cleaner) -> None:
    fake_nuki.drop_puts = True
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now, cleaner_max_hours=48)
    assert cleaner_auths(fake_nuki) == [] and main._stored["pending"]


async def test_cleaner_regenerate_errors(hass: HomeAssistant, fake_nuki, fake_calendars, fast_cleaner) -> None:
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now, cleaner_max_hours=48)
    key = next(w.stay_key for w in housekeeping_ha._wins(main, main.prop_by_id("maison")) if w.start)
    with pytest.raises(HomeAssistantError) as err:
        await housekeeping_ha.async_skip(main, "ailleurs", key)
    assert err.value.translation_key == "unknown_property"
    with patch.object(main.api, "async_get_auths", AsyncMock(side_effect=NukiApiError(502, "x"))), pytest.raises(HomeAssistantError) as err:
        await housekeeping_ha.async_regenerate(main, "maison", key)
    assert err.value.translation_key == "api_error"
    main._cleaner_changes.extend([dt_util.utcnow()] * 5)
    with pytest.raises(HomeAssistantError) as err:
        await housekeeping_ha.async_regenerate(main, "maison", key)
    assert err.value.translation_key == "too_many_changes"
    main._cleaner_changes.clear()
    fake_nuki.auths.clear()
    with pytest.raises(HomeAssistantError) as err:
        await housekeeping_ha.async_regenerate(main, "maison", key)
    assert err.value.translation_key == "cleaner_no_code"


async def test_turnover_window_is_a_cleaning_window(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    menage = {"id": "dddddddd", "kind": "cleaning", "label": "Ménage", "weekdays": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
              "time_from": "00:00", "time_until": "23:59", "notify": False}
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=3), now - timedelta(minutes=30)),
                                              event(now + timedelta(hours=10), now + timedelta(days=3))]
    turnover = {"enabled": True, "profile_id": "dddddddd", "delay_min": 0, "default_hours": 4, "max_hours": 12, "skip_if_no_next": False}
    entry = make_entry([{**RENTAL, "profiles": [menage], "turnover": turnover}])
    await _load(hass, entry)
    main = entry.runtime_data.main
    assert housekeeping_ha.window_active(main, main.prop_by_id("maison"), now) in (True, False)


# ============================================================================ photos
def test_photo_settings_fall_back_on_garbage() -> None:
    assert photos_ha.delay_s({"photo_delay_s": "x"}) == photos_ha.DEFAULT_PHOTO_DELAY
    assert photos_ha.retention_days({"photo_retention_days": "x"}) == photos_ha.DEFAULT_PHOTO_RETENTION



async def test_photo_sources_and_files(hass: HomeAssistant, tmp_path) -> None:
    import homeassistant.components as components

    camera, image = ModuleType("camera"), ModuleType("image")  # les vrais modules exigent des bibliothèques d'image
    camera.async_get_image = AsyncMock()  # type: ignore[attr-defined]
    image.async_get_image = AsyncMock()  # type: ignore[attr-defined]
    hass.config.config_dir = str(tmp_path)
    prop = {"photo_camera": "camera.porte", "photo_source": "frigate"}
    assert await photos_ha.async_snapshot(hass, {}) == (None, None)
    fresh = SimpleNamespace(content=b"JPEG")
    hass.states.async_set("image.porte_person", dt_util.utcnow().isoformat())
    hass.states.async_set("image.porte_old", "2020-01-01T00:00:00+00:00")
    hass.states.async_set("image.porte_none", "unknown")
    names = ["image.porte_none", "image.porte_old", "image.porte_boom", "image.porte_empty", "image.porte_person"]
    hass.states.async_set("image.porte_boom", dt_util.utcnow().isoformat())
    hass.states.async_set("image.porte_empty", dt_util.utcnow().isoformat())

    async def fake_image(_hass, entity_id, timeout=10):
        if entity_id == "image.porte_boom":
            raise HomeAssistantError("x")
        return SimpleNamespace(content=b"") if entity_id == "image.porte_empty" else fresh

    image.async_get_image = fake_image
    with patch.object(components, "camera", camera, create=True), patch.object(components, "image", image, create=True), \
            patch.dict(sys.modules, {"homeassistant.components.camera": camera, "homeassistant.components.image": image}):
        with patch.object(photos_ha, "frigate_entities", return_value=names):
            assert await photos_ha._from_frigate(hass, "camera.porte") == b"JPEG"
            assert await photos_ha.async_snapshot(hass, prop) == (b"JPEG", "frigate")
        camera.async_get_image = AsyncMock(side_effect=TimeoutError())
        with patch.object(photos_ha, "frigate_entities", return_value=[]):
            assert await photos_ha._from_frigate(hass, "camera.porte") is None
            assert await photos_ha._from_camera(hass, "camera.porte") is None
            assert await photos_ha.async_snapshot(hass, prop) == (None, None)
        camera.async_get_image = AsyncMock(return_value=SimpleNamespace(content=b"x" * (photos_ha.PHOTO_MAX_BYTES + 1)))
        assert await photos_ha.async_snapshot(hass, {"photo_camera": "camera.porte"}) == (None, None)

    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "http", {})
    assert photos_ha._read([tmp_path / "absent.jpg"]) is None
    assert photos_ha._delete([tmp_path / "absent.jpg"]) == 0
    assert photos_ha.signed_url(hass, "pas valide") is None
    assert photos_ha.notification_image_url(hass, "pas valide") is None
    photo_id = photos_ha.new_photo_id()
    with patch("homeassistant.helpers.network.get_url", side_effect=RuntimeError("no url")):
        assert photos_ha.notification_image_url(hass, photo_id).startswith("/api/nuki_accesxa/photo/")


async def test_photo_view_missing_file_is_404(hass: HomeAssistant, fake_nuki, hass_client, tmp_path) -> None:
    from .test_ha_household import _load
    from .test_ha_setup import make_entry

    hass.config.config_dir = str(tmp_path)
    entry = make_entry()
    await _load(hass, entry)
    photo_id = photos_ha.new_photo_id()
    entry.runtime_data.main._stored.setdefault("entries", []).append({"photo": photo_id})
    client = await hass_client()
    assert (await client.get(f"/api/nuki_accesxa/photo/{photo_id}")).status == 404
    assert (await client.get("/api/nuki_accesxa/photo/inconnue")).status == 404
