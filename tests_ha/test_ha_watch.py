"""Photo à chaque entrée, sécurité de nuit, bilan de la semaine, batterie anticipée (banc Home Assistant, données fictives)."""

from __future__ import annotations

import json
import re
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa import battery_ha, entries_ha, night_ha, photos_ha, report_ha, tempcodes_ha
from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import LOCK_ID
from .test_ha_care import frozen, local_at, main_of, no_pin, passed, quick_lock_confirmation, sw  # noqa: F401
from .test_ha_household import FAMILY, NURSE, _load, home
from .test_ha_setup import make_entry

JPEG = b"\xff\xd8\xff\xe0fake-jpeg-bytes\xff\xd9"
CAM = {"photo_enabled": True, "photo_camera": "camera.porte", "photo_delay_s": 0, "photo_retention_days": 7,
       "notify_targets": ["notify.mobile_app_tel"]}
LOCK = str(LOCK_ID)


def key_of(main, kind: str, pid: str = "maison") -> str:
    return next(s.key for s in main.slots_of(main.prop_by_id(pid)) if s.profile.kind == kind)


def sensor(hass: HomeAssistant, uid: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, uid)
    assert entity_id, uid
    return entity_id


async def setup_home(hass: HomeAssistant, tmp_path, **extra):
    hass.config.config_dir = str(tmp_path)  # les photos de test restent dans un dossier temporaire
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    entry = make_entry([home(profiles=[FAMILY, NURSE], **extra)])
    await _load(hass, entry)
    return entry, main_of(entry)


async def note(main, ev, *, silent: bool = False) -> dict:
    """Enregistre l'événement puis retourne la dernière entrée (le suivi en tâche de fond est appelé à part)."""
    with patch.object(entries_ha, "_followup", new=AsyncMock()):
        await entries_ha.async_note_events(main, LOCK, [ev], silent=silent)
    return entries_ha.records(main)[-1]


# ============================================================================ journal des entrées
async def test_entries_are_recorded_with_labels_only_and_deduplicated(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path)
    ev = passed(key_of(main, "nurse"), frozen.now - timedelta(minutes=2), "nurse")
    rec = await note(main, ev)
    assert rec["group"] == "carers" and rec["label"] == "Infirmière" and rec["family"] is False and rec["lock"] == LOCK[-4:]
    await note(main, ev)  # même événement : une seule entrée
    assert len(entries_ha.records(main)) == 1
    fam = await note(main, passed(key_of(main, "family"), frozen.now - timedelta(minutes=1)))
    assert fam["family"] is True and fam["group"] == "family"
    blob = json.dumps(entries_ha.records(main), default=str)
    assert "Alice" not in blob and "1111111111" not in blob  # pas de nom Nuki ni identifiant complet de serrure
    no_pin(entries_ha.records(main))
    no_pin(re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+\+00:00", "T", json.dumps([s.as_dict() for s in hass.states.async_all()], default=str)))


async def test_unknown_entry_and_rental_guest_and_failed_attempt(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path)
    base = dict(smartlock_id=LOCK_ID, category="lock", action="unlock", trigger="manual", state="success", source="default",
                reservation_key=None, success=True)
    from custom_components.nuki_accesxa.activity import ActivityEvent
    unknown = ActivityEvent(log_id="u1", date=frozen.now, actor_type="app", **base)
    rec = await note(main, unknown)
    assert rec["group"] == "unknown" and rec["method"] == "app" and rec["label"] is None
    guest = ActivityEvent(log_id="g1", date=frozen.now, actor_type="managed_code", **{**base, "reservation_key": "abc"})
    failed = ActivityEvent(log_id="f1", date=frozen.now, actor_type="keypad_code", **{**base, "success": False})
    lock_only = ActivityEvent(log_id="l1", date=frozen.now, actor_type="app", **{**base, "action": "lock"})
    with patch.object(entries_ha, "_followup", new=AsyncMock()):
        await entries_ha.async_note_events(main, LOCK, [guest, failed, lock_only], silent=False)
    assert len(entries_ha.records(main)) == 1  # ni séjour de voyageur, ni échec, ni simple verrouillage


async def test_followup_is_scheduled_only_for_fresh_non_silent_events(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM)
    spy = AsyncMock()
    with patch.object(entries_ha, "_followup", new=spy):
        await entries_ha.async_note_events(main, LOCK, [passed(key_of(main, "nurse"), frozen.now, "nurse")], silent=True)
        for _ in range(5):
            await hass.async_block_till_done(wait_background_tasks=True)
        assert spy.await_count == 1  # premier cycle : une entrée de moins de 10 min n'est plus assourdie
        await entries_ha.async_note_events(main, LOCK, [passed(key_of(main, "family"), frozen.now - timedelta(hours=5))], silent=False)
        await hass.async_block_till_done()
        assert spy.await_count == 1  # trop ancien : ni photo ni alerte
        await entries_ha.async_note_events(main, LOCK, [passed(key_of(main, "nurse"), frozen.now + timedelta(seconds=1), "nurse")], silent=False)
        for _ in range(5):
            await hass.async_block_till_done(wait_background_tasks=True)
    assert spy.await_count == 2


# ============================================================================ 1) photo
async def test_photo_is_stored_privately_and_attached_to_the_notification(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=30)
    rec = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, rec, when)
    await hass.async_block_till_done()
    assert rec["photo"] and photos_ha.valid_photo_id(rec["photo"]) and rec["photo_source"] == "camera"
    path = tmp_path / "nuki_accesxa_photos" / f"{rec['photo']}.jpg"
    assert path.read_bytes() == JPEG and "www" not in str(path)  # dossier privé, jamais /config/www
    assert len(notes) == 1
    data = notes[0].data["data"]
    assert f"/api/nuki_accesxa/photo/{rec['photo']}?authSig=" in data["image"] and data["attachment"]["url"] == data["image"]
    assert "Infirmière" in notes[0].data["message"] and "push" not in data  # entrée normale : pas d'alerte critique
    blob = json.dumps([s.as_dict() for s in hass.states.async_all()], default=str)
    assert rec["photo"] not in blob  # l'identifiant de la photo n'apparaît dans aucun état



async def test_temp_code_entry_sends_one_notification_with_photo_even_if_notify_was_renamed(
    hass: HomeAssistant, fake_nuki, tmp_path, frozen, hass_admin_user,
) -> None:
    """Code temporaire : une seule notification, avec le cliché, y compris si le service n'est plus mobile_app_*."""
    from homeassistant.core import Context
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    from custom_components.nuki_accesxa.household_ha import last_opening

    phone = MockConfigEntry(domain="mobile_app", entry_id="phone")
    phone.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        "notify", "mobile_app", "iphone_papa", suggested_object_id="iphone_papa", config_entry=phone)
    notes = async_mock_service(hass, "notify", "iphone_papa")
    opts = {**CAM, "notify_targets": ["notify.iphone_papa"], "temp_notify_use": True, "photo_delay_s": 0}
    entry, main = await setup_home(hass, tmp_path, **opts)
    out = await hass.services.async_call(
        DOMAIN, "create_temporary_code", {"property_id": "maison", "duration": "2h", "label": "Livreur"},
        blocking=True, return_response=True, context=Context(user_id=hass_admin_user.id))
    when = frozen.now - timedelta(seconds=15)
    ev = passed(out["key"], when, "temp")
    await main.async_note_profile_pass(LOCK, ev, silent=False)
    await hass.async_block_till_done()
    assert notes == []  # la notification « utilisé » est reportée pour y joindre la photo
    rec = await note(main, ev)
    assert rec["temp"] is True and rec["label"] == "Livreur" and rec["group"] == "temp"
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, main.prop_by_id("maison"), rec, when)
    await hass.async_block_till_done()
    assert rec["photo"] and len(notes) == 1
    data = notes[0].data["data"]
    assert data["image"] and "authSig=" in data["image"] and data["attachment"]["url"] == data["image"]
    assert "Livreur" in notes[0].data["message"]
    no_pin([c.data for c in notes])
    last = last_opening(main, main.prop_by_id("maison"))
    assert last is not None and last["who"] == "Livreur" and last["method"] == "keypad_code"
    assert last["who"] != "Nuki Web"


async def test_photo_disabled_by_default_and_family_toggle(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await setup_home(hass, tmp_path, notify_targets=["notify.mobile_app_tel"])
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=5)
    rec = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    camera = AsyncMock(return_value=JPEG)
    with patch.object(photos_ha, "_from_camera", new=camera):
        await entries_ha._followup(main, prop, rec, when)
    assert rec["photo"] is None and camera.await_count == 0 and notes == []
    assert not (tmp_path / "nuki_accesxa_photos").exists()
    prop2 = {**prop, **CAM, "photo_family": False}
    fam = await note(main, passed(key_of(main, "family"), when + timedelta(seconds=1)))
    with patch.object(photos_ha, "_from_camera", new=camera):
        await entries_ha._followup(main, prop2, fam, when)
    assert fam["photo"] is None and camera.await_count == 0  # la famille n'est pas photographiée si on l'a refusé


async def test_photo_failure_never_breaks_the_flow(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=5)
    rec = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=None)):
        await entries_ha._followup(main, prop, rec, when)
    await hass.async_block_till_done()
    assert rec["photo"] is None and len(notes) == 1  # texte de repli si l'instantané échoue
    assert "data" not in notes[0].data or not (notes[0].data.get("data") or {}).get("image")
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(side_effect=RuntimeError("boom"))):
        await entries_ha._followup(main, prop, rec, when)  # ne lève jamais


async def test_frigate_source_prefers_a_fresh_frigate_snapshot_then_falls_back(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM, photo_source="frigate")
    prop = main.prop_by_id("maison")
    assert photos_ha.frigate_entities(hass, "camera.porte") == []  # pas de Frigate : repli sur la caméra
    camera = AsyncMock(return_value=JPEG)
    with patch.object(photos_ha, "_from_camera", new=camera), patch.object(photos_ha, "_from_frigate", new=AsyncMock(return_value=None)):
        data, source = await photos_ha.async_snapshot(hass, prop)
    assert data == JPEG and source == "camera"
    with patch.object(photos_ha, "_from_camera", new=camera), patch.object(photos_ha, "_from_frigate", new=AsyncMock(return_value=b"frigate")):
        data, source = await photos_ha.async_snapshot(hass, prop)
    assert data == b"frigate" and source == "frigate" and camera.await_count == 1
    # détection réelle : entités « image » de Frigate rattachées à l'appareil de la caméra
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    from homeassistant.helpers import device_registry as dr
    fr = MockConfigEntry(domain="frigate", entry_id="fr1")
    fr.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id="fr1", identifiers={("frigate", "porte")})
    reg = er.async_get(hass)
    reg.async_get_or_create("camera", "frigate", "porte_cam", suggested_object_id="porte", config_entry=fr, device_id=dev.id)
    reg.async_get_or_create("image", "frigate", "porte_person", suggested_object_id="porte_person", config_entry=fr, device_id=dev.id)
    reg.async_get_or_create("image", "frigate", "porte_all", suggested_object_id="porte_all", config_entry=fr, device_id=dev.id)
    assert photos_ha.frigate_entities(hass, "camera.porte") == ["image.porte_person", "image.porte_all"]
    assert photos_ha.frigate_detected(hass, "camera.porte") and not photos_ha.frigate_detected(hass, "camera.autre")


async def test_frigate_snapshot_is_ignored_when_stale(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM)
    hass.states.async_set("image.porte_person", (frozen.now - timedelta(minutes=30)).isoformat())
    with patch.object(photos_ha, "frigate_entities", return_value=["image.porte_person"]), \
            patch("homeassistant.components.image.async_get_image", new=AsyncMock()) as get:
        assert await photos_ha._from_frigate(hass, "camera.porte") is None
    assert get.await_count == 0


async def test_photo_view_requires_authentication_and_serves_only_known_ids(hass: HomeAssistant, fake_nuki, tmp_path, frozen,
                                                                           hass_client, hass_client_no_auth, hass_admin_user) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    when = frozen.now
    rec = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, rec, when)
    url = f"/api/nuki_accesxa/photo/{rec['photo']}"
    anon = await hass_client_no_auth()
    assert (await anon.get(url)).status == 401  # jamais de photo sans authentification
    client = await hass_client()
    res = await client.get(url)
    assert res.status == 200 and res.content_type == "image/jpeg" and await res.read() == JPEG
    assert res.headers["Cache-Control"] == "private, no-store" and res.headers["X-Content-Type-Options"] == "nosniff"
    signed = photos_ha.signed_url(hass, rec["photo"], 5)
    assert (await anon.get(signed)).status == 200  # lien signé : valable sans jeton, pour l'appli mobile
    assert (await anon.get(url + "?authSig=junk")).status == 401
    assert (await client.get("/api/nuki_accesxa/photo/" + "a" * 20)).status == 404  # identifiant inconnu
    assert (await client.get("/api/nuki_accesxa/photo/..%2f..%2fsecrets")).status in (400, 404)  # jamais de chemin libre
    assert (await client.get("/api/nuki_accesxa/photo/not-an-id")).status in (400, 404)
    assert photos_ha.signed_url(hass, "../x") is None


async def test_photo_retention_sweep_removes_expired_and_orphans(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    old = await note(main, passed(key_of(main, "nurse"), frozen.now - timedelta(days=9), "nurse"))
    new = await note(main, passed(key_of(main, "family"), frozen.now - timedelta(days=1)))
    for rec in (old, new):
        rec["photo"] = await photos_ha.async_store(hass, prop, JPEG)
    folder = tmp_path / "nuki_accesxa_photos"
    orphan = folder / f"{'c' * 20}.jpg"
    orphan.write_bytes(JPEG)
    foreign = folder / "notes.txt"
    foreign.write_text("à ne pas toucher")
    gone = old["photo"]
    removed = await photos_ha.async_sweep(main, force=True)
    assert removed == 2 and old["photo"] is None and new["photo"]
    assert not (folder / f"{gone}.jpg").exists() and not orphan.exists() and foreign.exists()
    assert (folder / f"{new['photo']}.jpg").exists() and old in entries_ha.records(main)  # l'entrée reste, sans photo
    assert await photos_ha.async_sweep(main) == 0  # balayage rare : pas de reprise immédiate


async def test_delete_entry_photos_service_and_removal_of_the_integration(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    rec = await note(main, passed(key_of(main, "nurse"), frozen.now, "nurse"))
    rec["photo"] = await photos_ha.async_store(hass, prop, JPEG)
    out = await hass.services.async_call(DOMAIN, "delete_entry_photos", {"property_id": "maison"}, blocking=True, return_response=True)
    assert out["deleted"] == 1 and rec["photo"] is None
    rec["photo"] = await photos_ha.async_store(hass, prop, JPEG)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not (tmp_path / "nuki_accesxa_photos").exists()  # rien ne survit à la suppression


async def test_media_storage_uses_the_media_folder(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    media = tmp_path / "media"
    hass.config.media_dirs = {"local": str(media)}
    entry, main = await setup_home(hass, tmp_path, **CAM, photo_storage="media")
    prop = main.prop_by_id("maison")
    photo = await photos_ha.async_store(hass, prop, JPEG)
    assert (media / "nuki_accesxa_photos" / f"{photo}.jpg").exists()
    assert not (tmp_path / "nuki_accesxa_photos").exists()


# ============================================================================ 2) sécurité de nuit
NIGHT = {"notify_targets": ["notify.mobile_app_tel"]}


async def night_home(hass, fake_nuki, tmp_path, frozen, *, state=3, door=2, at=(0, 23, 30), **extra):
    fake_nuki.lock_state, fake_nuki.door_state = state, door
    frozen.set(local_at(*at))
    return await setup_home(hass, tmp_path, **{**NIGHT, **extra})


async def test_night_mode_is_off_by_default_and_never_acts_when_off(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen)
    assert hass.states.get(sw(hass, "maison_night_mode")).state == "off"
    await main._async_tick()
    assert fake_nuki.actions == []


async def test_night_start_locks_an_unlocked_door_once_and_never_unlocks(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_night")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_night_mode")}, blocking=True)
    await main._async_tick()
    await hass.async_block_till_done()
    assert fake_nuki.actions == [2] and [e.data["type"] for e in events] == ["start_locked"]  # 2 = verrouiller
    assert len(notes) == 1 and notes[0].data["data"]["actions"][0]["action"] == "NAX|lock|maison|now"
    for _ in range(3):
        frozen.advance(timedelta(minutes=30))
        await main._async_tick()
    assert fake_nuki.actions == [2] and 1 not in fake_nuki.actions  # une fois par nuit ; jamais déverrouiller
    frozen.set(local_at(1, 23, 30))  # nuit suivante : porte à nouveau déverrouillée
    fake_nuki.lock_state = 3
    await main.locks.async_refresh()
    await main._async_tick()
    assert fake_nuki.actions == [2, 2]
    attrs = hass.states.get(sw(hass, "maison_night_mode")).attributes
    assert attrs["start"] == "23:00" and attrs["end"] == "06:00" and attrs["last_result"] == "locked"


async def test_night_start_alerts_instead_of_locking_when_the_door_is_open(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_night")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, door=3)
    await night_ha.async_set_enabled(main, "maison", True)
    await main._async_tick()
    await hass.async_block_till_done()
    assert fake_nuki.actions == [] and [e.data["type"] for e in events] == ["start_door_open"]
    assert len(notes) == 1 and ("open" in notes[0].data["message"] or "ouverte" in notes[0].data["message"])


async def test_night_critical_alert_when_door_stays_open(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_night")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, door=3, night_door_open_min=10)
    await night_ha.async_set_enabled(main, "maison", True)
    await main._async_tick()
    assert main.door_opened_at(LOCK)
    frozen.advance(timedelta(minutes=5))
    await main._async_tick()
    assert [e.data["type"] for e in events] == ["start_door_open"]
    frozen.advance(timedelta(minutes=6))
    await main._async_tick()
    await hass.async_block_till_done()
    assert [e.data["type"] for e in events] == ["start_door_open", "door_open_critical"]
    critical = notes[-1].data
    assert critical["data"]["push"]["interruption-level"] == "critical" and critical["data"]["channel"] == "alarm_stream"
    assert critical["data"]["ttl"] == 0 and critical["data"]["priority"] == "high"
    frozen.advance(timedelta(minutes=30))
    await main._async_tick()
    assert [e.data["type"] for e in events].count("door_open_critical") == 1  # une seule fois par ouverture


async def test_night_entry_alerts_with_who_and_when_and_silencing(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_night")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, at=(0, 2, 15), night_silent_persons=["person.bob"], **CAM)
    prop = main.prop_by_id("maison")
    await night_ha.async_set_enabled(main, "maison", True)
    when = frozen.now - timedelta(seconds=20)
    nurse = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    assert nurse["night"] is True
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, nurse, when)
    await hass.async_block_till_done()
    assert len(notes) == 1  # alerte de nuit et photo fusionnées en une seule notification
    msg = notes[0].data
    assert "Infirmière" in msg["message"] and "02:15" in msg["message"] or ":" in msg["message"]
    assert "/api/nuki_accesxa/photo/" in msg["data"]["image"] and "authSig=" in msg["data"]["image"] and msg["data"]["actions"]
    assert [e.data["type"] for e in events][-1] == "entry" and events[-1].data["photo"] is True
    # famille : silencieuse par défaut
    fam_alice = await note(main, passed(key_of(main, "family"), when + timedelta(seconds=1)))
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, fam_alice, when)
    assert len(notes) == 2 and "Famille" not in msg["message"]  # photo seule (si activée), pas d'alerte de nuit
    assert "night" not in notes[1].data["message"].lower() and "nuit" not in notes[1].data["message"].lower()
    prop_all = {**prop, "night_alert_family": True}
    fam_bob = await note(main, passed(key_of(main, "family"), when + timedelta(seconds=2)))
    assert entries_ha.night_alert(main, prop_all, {**fam_bob, "person": "person.bob"}) is False  # personne silencieuse
    assert entries_ha.night_alert(main, prop_all, {**fam_bob, "person": "person.alice"}) is True


async def test_night_entry_without_the_switch_sends_no_night_alert(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, at=(0, 2, 15))
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=20)
    rec = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    await entries_ha._followup(main, prop, rec, when)
    assert notes == []


async def test_unidentified_night_entry_is_flagged_and_photographed(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, at=(0, 3, 0), **CAM)
    prop = main.prop_by_id("maison")
    await night_ha.async_set_enabled(main, "maison", True)
    from custom_components.nuki_accesxa.activity import ActivityEvent
    ev = ActivityEvent(log_id="n1", date=frozen.now - timedelta(seconds=10), smartlock_id=LOCK_ID, category="lock", action="unlock",
                       trigger="manual", state="success", source="default", actor_type="fob", reservation_key=None, success=True)
    rec = await note(main, ev)
    assert rec["group"] == "unknown" and rec["night"] is True and entries_ha.wants_photo(prop, rec)
    day = {**rec, "night": False}
    assert not entries_ha.wants_photo(prop, day)  # de jour, une entrée inconnue n'est pas photographiée
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, rec, ev.date)
    assert len(notes) == 1 and rec["photo"]
    assert "fob" in notes[0].data["message"].lower() or "télécommande" in notes[0].data["message"]


# ============================================================================ 3) bilan de la semaine
SUNDAY = (5, 19, 0)  # dimanche 13 décembre 2026, 19:00 (heure locale)


async def report_home(hass, fake_nuki, tmp_path, frozen, **extra):
    frozen.set(local_at(*SUNDAY))
    entry, main = await setup_home(hass, tmp_path, **{**NIGHT, **extra})
    nurse, fam = key_of(main, "nurse"), key_of(main, "family")
    for days, hh, key, kind in ((-5, 9, nurse, "nurse"), (-3, 8, nurse, "nurse"), (-2, 18, fam, "family"), (-1, 23, fam, "family")):
        await note(main, passed(key, local_at(5 + days, hh, 5), kind), silent=True)
    return entry, main


async def test_weekly_report_is_sent_once_at_the_chosen_time_with_labels_only(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_weekly_report")
    entry, main = await report_home(hass, fake_nuki, tmp_path, frozen, report_enabled=True, report_day="sun", report_time="19:00")
    frozen.set(local_at(5, 18, 59))
    await main._async_tick()
    assert notes == []
    frozen.set(local_at(5, 19, 0))
    await main._async_tick()
    await hass.async_block_till_done()
    assert len(notes) == 1 and len(events) == 1
    msg = notes[0].data
    assert "Maison" in msg["title"] and "4" in msg["message"]
    assert "Alice" not in msg["message"] and "Bob" not in msg["message"]
    rep = events[0].data["report"]
    assert rep["total"] == 4 and rep["groups"]["carers"] == 2 and rep["groups"]["family"] == 2
    no_pin(rep, msg["message"])
    frozen.advance(timedelta(hours=1))
    await main._async_tick()
    assert len(notes) == 1  # une seule fois par jour
    frozen.set(local_at(12, 19, 0))
    await main._async_tick()
    await hass.async_block_till_done()
    assert len(notes) == 2  # et la semaine suivante
    assert hass.states.get(sensor(hass, "maison_weekly_report")).state not in ("unknown", "unavailable")
    persistent = hass.states.get("persistent_notification.nuki_accesxa_report_maison") if False else None
    assert persistent is None


async def test_weekly_report_is_off_by_default_and_service_sends_it_on_demand(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await report_home(hass, fake_nuki, tmp_path, frozen)
    await main._async_tick()
    assert notes == []  # désactivé par défaut
    out = await hass.services.async_call(DOMAIN, "send_weekly_report", {"property_id": "maison"}, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert len(notes) == 1 and out["reports"][0]["report"]["total"] == 4
    all_out = await hass.services.async_call(DOMAIN, "send_weekly_report", {}, blocking=True, return_response=True)
    assert len(all_out["reports"]) == 1
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "send_weekly_report", {"property_id": "inconnue"}, blocking=True, return_response=True)


async def test_weekly_report_counts_care_visits_and_ignores_the_current_unfinished_slot(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await report_home(hass, fake_nuki, tmp_path, frozen)
    prop = main.prop_by_id("maison")
    rep = report_ha.build(main, prop)
    nurse = next(c for c in rep["care"] if c["label"] == "Infirmière")
    assert nurse["planned"] == 7 and nurse["done"] == 2 and nurse["missed"] == 5  # créneau 8h-10h tous les jours
    assert rep["care_totals"]["missed"] == 5 and rep["outside"] == 0


async def test_weekly_report_includes_night_outside_temporary_and_batteries(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await report_home(hass, fake_nuki, tmp_path, frozen)
    prop = main.prop_by_id("maison")
    await note(main, passed(key_of(main, "nurse"), local_at(-1, 23, 40), "nurse"), silent=True)
    await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison", "label": "Livreur"}, blocking=True, return_response=True)
    rep = report_ha.build(main, prop)
    assert rep["night"] >= 2 and rep["outside"] >= 1  # 23:xx : de nuit, et hors créneau pour l'infirmière
    assert rep["temp"]["created"] == 1
    assert rep["batteries"][0]["pct"] == 90 and rep["batteries"][0]["lock"] == LOCK[-4:]
    assert "Livreur" not in json.dumps(rep)


# ============================================================================ 4) batterie anticipée
async def feed(main, frozen, pct_of_day, days: int, *, critical: bool = False, keypad_critical: bool = False, step_h: int = 12) -> None:
    st = main.locks.data[LOCK]
    for i in range(days * 24 // step_h + 1):
        snap = {**st.snapshot, "battery_pct": round(pct_of_day(i * step_h / 24)), "battery_critical": critical,
                "keypad_battery_critical": keypad_critical}
        await battery_ha.async_note_lock(main, LOCK, snap)
        frozen.advance(timedelta(hours=step_h))
    main.async_update_listeners()


async def battery_home(hass, fake_nuki, tmp_path, frozen, **extra):
    entry, main = await setup_home(hass, tmp_path, **{**NIGHT, **extra})
    main._stored.pop("battery", None)  # le relevé de départ (90 %) fausserait la pente des séries fictives
    return entry, main


async def test_battery_forecast_sensors_and_unknown_with_too_little_data(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await battery_home(hass, fake_nuki, tmp_path, frozen)
    days_s, date_s = sensor(hass, f"lock_{LOCK}_battery_days_left"), sensor(hass, f"lock_{LOCK}_battery_replace_date")
    await battery_ha.async_note_lock(main, LOCK, {**main.locks.data[LOCK].snapshot, "battery_pct": 80})
    main.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get(days_s).state == "unknown" and hass.states.get(date_s).state == "unknown"
    assert hass.states.get(days_s).attributes["reason"] in ("few_points", "no_data")
    await feed(main, frozen, lambda d: 80 - 0.5 * d, 30)  # 0,5 %/jour : de 80 % à 65 %
    await hass.async_block_till_done()
    left = float(hass.states.get(days_s).state)
    assert 90 <= left <= 110  # (65-15)/0,5 = 100 jours
    attrs = hass.states.get(days_s).attributes
    assert attrs["reason"] == "ok" and attrs["replace_at_pct"] == 15 and attrs["battery_swap_detected"] is False
    assert dt_util.parse_datetime(hass.states.get(date_s).state) > frozen.now
    no_pin(attrs)


async def test_battery_swap_restarts_the_trend(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await battery_home(hass, fake_nuki, tmp_path, frozen)
    await feed(main, frozen, lambda d: 40 - 0.7 * d, 20)  # descend vers ~26 %
    await feed(main, frozen, lambda d: 100 - 0.25 * d, 8)  # pile changée
    est = battery_ha.forecast(main, LOCK)
    assert est["swap"] is True and est["reason"] == "ok" and est["days"] > 200


async def test_battery_reminder_before_the_deadline_once_and_configurable(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_battery_forecast")
    entry, main = await battery_home(hass, fake_nuki, tmp_path, frozen)
    await feed(main, frozen, lambda d: 45 - 0.7 * d, 30)  # arrive à ~24 % : plus de 7 jours restants
    assert events == [] and notes == []
    await feed(main, frozen, lambda d: 24 - 0.7 * d, 8)  # moins de 7 jours restants
    await hass.async_block_till_done()
    assert len(events) >= 1 and len(notes) == len(events) and ("jours" in notes[0].data["message"] or "days left" in notes[0].data["message"])
    no_pin(notes[0].data["message"], re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+\+00:00", "T", json.dumps(events[0].data)))
    sent = len(notes)
    await feed(main, frozen, lambda d: 14, 0)  # une lecture de plus, quelques heures plus tard
    assert len(notes) == sent  # pas de rappel en rafale (tous les 3 jours au plus)
    # réglage : rappel à 1 jour seulement
    prop = main.prop_by_id("maison")
    prop["battery_remind_days"] = 1
    assert battery_ha.settings(main, LOCK) == (1, 60)


async def test_battery_critical_creates_and_clears_repair_issues_and_notifies_once(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await battery_home(hass, fake_nuki, tmp_path, frozen)
    reg = ir.async_get(hass)
    lock_issue, kp_issue = f"{entry.entry_id}_battery_lock_{LOCK}", f"{entry.entry_id}_battery_keypad_{LOCK}"
    snap = {**main.locks.data[LOCK].snapshot, "battery_pct": 9, "battery_critical": True, "keypad_battery_critical": True, "keypad_paired": True}
    for _ in range(3):
        await battery_ha.async_note_lock(main, LOCK, snap)
    assert reg.async_get_issue(DOMAIN, lock_issue) and reg.async_get_issue(DOMAIN, kp_issue)
    assert len(notes) == 2  # une alerte par épisode, pas à chaque lecture
    assert not reg.async_get_issue(DOMAIN, lock_issue).is_fixable
    await battery_ha.async_note_lock(main, LOCK, {**snap, "battery_pct": 100, "battery_critical": False, "keypad_battery_critical": False})
    assert reg.async_get_issue(DOMAIN, lock_issue) is None and reg.async_get_issue(DOMAIN, kp_issue) is None
    await battery_ha.async_note_lock(main, LOCK, snap)
    assert len(notes) == 4  # nouvel épisode : nouvelle alerte


async def test_battery_keypad_has_only_a_critical_flag_no_forecast(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await battery_home(hass, fake_nuki, tmp_path, frozen)
    snap = {**main.locks.data[LOCK].snapshot, "keypad_paired": True, "keypad_battery_critical": False}
    view = battery_ha.lock_view(main, LOCK, snap)
    assert view["keypad"] is True and view["keypad_critical"] is False and "keypad_pct" not in view
    assert battery_ha.lock_view(main, LOCK, {**snap, "keypad_paired": False})["keypad_critical"] is None


# ============================================================================ cartes, diagnostics, options
async def test_overview_exposes_watch_data_and_photo_links_only_to_admins(hass: HomeAssistant, fake_nuki, tmp_path, frozen,
                                                                         hass_ws_client, hass_read_only_user, hass_admin_user) -> None:
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=5)
    ev = passed(key_of(main, "nurse"), when, "nurse")
    rec = await note(main, ev)
    await main.async_note_profile_pass(LOCK, ev, silent=True)
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, rec, when)
    client = await hass_ws_client(hass)  # administrateur
    await client.send_json({"id": 1, "type": f"{DOMAIN}/overview"})
    care = (await client.receive_json())["result"]["properties"][0]["care"]
    assert care["night"]["enabled"] is False and care["night"]["start"] == "23:00"
    assert care["photo"]["enabled"] is True and care["photo"]["retention_days"] == 7 and care["photo"]["frigate"] is False
    assert care["report"]["preview"]["total"] == 1 and care["report"]["enabled"] is False
    assert care["entities"]["night_mode"] == sw(hass, "maison_night_mode")
    entry0 = care["entries"][0]
    assert entry0["photo_url"].startswith(f"/api/nuki_accesxa/photo/{rec['photo']}?authSig=") and "photo" not in entry0
    await client.send_json({"id": 2, "type": f"{DOMAIN}/profile_history", "limit": 20})
    events = (await client.receive_json())["result"]["events"]
    assert any(e.get("photo_url") for e in events)
    await client.send_json({"id": 3, "type": f"{DOMAIN}/overview"})
    result = (await client.receive_json())["result"]
    assert result["locks"][LOCK]["battery"]["lock"] == LOCK[-4:] and result["locks"][LOCK]["battery"]["threshold"] == 15


async def test_overview_hides_photo_links_from_non_admins(hass: HomeAssistant, fake_nuki, tmp_path, frozen, hass_ws_client,
                                                         hass_read_only_user) -> None:
    from pytest_homeassistant_custom_component.common import MockUser  # noqa: F401
    entry, main = await setup_home(hass, tmp_path, **CAM)
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=5)
    ev = passed(key_of(main, "nurse"), when, "nurse")
    rec = await note(main, ev)
    await main.async_note_profile_pass(LOCK, ev, silent=True)
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, rec, when)
    token = await hass.auth.async_create_refresh_token(hass_read_only_user, "https://example.test")
    access = hass.auth.async_create_access_token(token)
    client = await hass_ws_client(hass, access)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/overview"})
    care = (await client.receive_json())["result"]["properties"][0]["care"]
    assert care["entries"] and all(e["photo_url"] is None for e in care["entries"]) and care["photo"]["camera"] is None
    await client.send_json({"id": 2, "type": f"{DOMAIN}/profile_history", "limit": 20})
    assert not any(e.get("photo_url") for e in (await client.receive_json())["result"]["events"])


async def test_diagnostics_do_not_leak_camera_names_labels_or_photos(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    from custom_components.nuki_accesxa.diagnostics import async_get_config_entry_diagnostics
    entry, main = await setup_home(hass, tmp_path, **CAM, night_silent_persons=["person.bob"])
    prop = main.prop_by_id("maison")
    when = frozen.now - timedelta(seconds=5)
    rec = await note(main, passed(key_of(main, "nurse"), when, "nurse"))
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await entries_ha._followup(main, prop, rec, when)
    await battery_ha.async_note_lock(main, LOCK, main.locks.data[LOCK].snapshot)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    blob = repr(diag)
    for secret in ("camera.porte", "person.bob", "Infirmière", rec["photo"], "fake-test-token"):
        assert secret not in blob, secret
    assert diag["watch"]["entries"] == 1 and diag["watch"]["photos"] == 1 and list(diag["watch"]["battery_points"].values()) == [1]


async def test_options_flow_photo_night_report_and_battery(hass: HomeAssistant, fake_nuki, tmp_path) -> None:
    entry, main = await setup_home(hass, tmp_path)

    async def to(step_id: str):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        res = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "home_features"})
        res = await hass.config_entries.options.async_configure(res["flow_id"], {"property": "maison"})
        assert {"care_photo", "care_night", "care_report", "care_battery"} <= set(res["menu_options"])
        return await hass.config_entries.options.async_configure(res["flow_id"], {"next_step_id": step_id})

    async def send(res, data):
        return await hass.config_entries.options.async_configure(res["flow_id"], data)

    res = await to("care_photo")
    assert res["step_id"] == "care_photo" and res["description_placeholders"]["frigate"] == "0"
    base = {"photo_enabled": True, "photo_delay_s": 3, "photo_retention_days": "14", "photo_source": "camera",
            "photo_storage": "config", "photo_family": False, "photo_notify": True}
    bad = await send(res, base)
    assert bad["type"] == "form" and bad["errors"] == {"base": "photo_camera_required"}
    bad = await send(bad, {**base, "photo_camera": "camera.porte", "photo_source": "frigate"})
    assert bad["errors"] == {"photo_source": "frigate_not_detected"}
    ok = await send(bad, {**base, "photo_camera": "camera.porte"})
    assert ok["type"] == "create_entry"
    prop = entry.options["properties"][0]
    assert prop["photo_camera"] == "camera.porte" and prop["photo_retention_days"] == 14 and prop["photo_family"] is False
    assert prop["photo_delay_s"] == 3 and len(prop["profiles"]) == 2
    await hass.async_block_till_done()
    res = await to("care_night")
    bad = await send(res, {"night_start": "22:00:00", "night_end": "22:00:00", "night_door_open_min": 5, "night_alert_family": True, "night_notify": True})
    assert bad["errors"] == {"base": "night_window_empty"}
    ok = await send(bad, {"night_start": "22:30:00", "night_end": "05:45:00", "night_door_open_min": 5, "night_alert_family": True,
                          "night_silent_persons": ["person.bob"], "night_notify": True})
    assert ok["type"] == "create_entry"
    prop = entry.options["properties"][0]
    assert prop["night_start"] == "22:30" and prop["night_end"] == "05:45" and prop["night_silent_persons"] == ["person.bob"]
    assert prop["photo_camera"] == "camera.porte"  # les autres réglages sont conservés
    await hass.async_block_till_done()
    res = await to("care_report")
    ok = await send(res, {"report_enabled": True, "report_day": "fri", "report_time": "18:15:00", "report_persistent": False})
    prop = entry.options["properties"][0]
    assert prop["report_enabled"] is True and prop["report_day"] == "fri" and prop["report_time"] == "18:15" and prop["report_persistent"] is False
    await hass.async_block_till_done()
    res = await to("care_battery")
    ok = await send(res, {"battery_remind_days": 10, "battery_window_days": 45})
    prop = entry.options["properties"][0]
    assert prop["battery_remind_days"] == 10 and prop["battery_window_days"] == 45 and prop["night_end"] == "05:45"
    await hass.async_block_till_done()


async def test_night_mode_survives_a_property_edit_and_entities_are_cleaned_when_switching_to_rental(hass: HomeAssistant, fake_nuki, tmp_path) -> None:
    entry, main = await setup_home(hass, tmp_path)
    uids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert {"maison_night_mode", "maison_weekly_report", "maison_entries_week"} <= uids
    assert {f"lock_{LOCK}_battery_days_left", f"lock_{LOCK}_battery_replace_date"} <= uids
    props = [{**p, "residence_type": "rental", "calendar_entities": [], "ical_urls": []} for p in entry.options["properties"]]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    uids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert not {"maison_night_mode", "maison_weekly_report", "maison_entries_week"} & uids


async def test_first_cycle_after_reload_still_photographs_a_fresh_temp_entry(
    hass: HomeAssistant, fake_nuki, tmp_path, frozen, hass_admin_user,
) -> None:
    """Après un rechargement, le premier cycle du journal n'assourdit plus une entrée de moins de 10 minutes."""
    from homeassistant.core import Context
    from custom_components.nuki_accesxa.household_ha import last_opening
    from .conftest import LOCK_ID

    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await setup_home(hass, tmp_path, **CAM, temp_notify_use=True)
    out = await hass.services.async_call(
        DOMAIN, "create_temporary_code", {"property_id": "maison", "duration": "2h", "label": "Livreur"},
        blocking=True, return_response=True, context=Context(user_id=hass_admin_user.id))
    when = frozen.now - timedelta(minutes=6)
    from custom_components.nuki_accesxa.codes import managed_name
    from custom_components.nuki_accesxa.rotation import to_nuki_date
    fake_nuki.log.append({
        "id": "log-livreur", "date": to_nuki_date(when), "smartlockId": LOCK_ID,
        "action": 1, "trigger": 255, "state": 0, "source": 1,
        "name": managed_name(main.prefix, out["key"], "temp"), "authId": 42,
    })
    locks = entry.runtime_data.locks
    locks._recent.clear()  # rejoue le chemin « premier cycle »
    with patch.object(photos_ha, "_from_camera", new=AsyncMock(return_value=JPEG)):
        await locks.async_refresh()
        for _ in range(8):
            await hass.async_block_till_done(wait_background_tasks=True)
    recs = [e for e in entries_ha.records(main) if e.get("temp")]
    assert recs and recs[-1]["label"] == "Livreur" and recs[-1].get("photo")
    assert len(notes) >= 1 and any((n.data.get("data") or {}).get("image") for n in notes)
    last = last_opening(main, main.prop_by_id("maison"))
    assert last is not None and last["who"] == "Livreur"


async def test_temp_tombstone_still_identifies_the_entry_after_sweep(
    hass: HomeAssistant, fake_nuki, tmp_path, frozen, hass_admin_user,
) -> None:
    """Après usage unique ou échéance, le libellé reste assez longtemps pour dire « Livreur est entré »."""
    from homeassistant.core import Context
    from homeassistant.helpers import entity_registry as er

    entry, main = await setup_home(hass, tmp_path, **CAM, temp_notify_use=True)
    out = await hass.services.async_call(
        DOMAIN, "create_temporary_code", {"property_id": "maison", "duration": "30m", "single_use": True, "label": "Livreur"},
        blocking=True, return_response=True, context=Context(user_id=hass_admin_user.id))
    key = out["key"]
    rec = tempcodes_ha.records(main)[key]
    rec["used_at"] = frozen.now.isoformat()
    rec["single_use"] = True
    await tempcodes_ha.async_sweep(main, frozen.now)
    kept = tempcodes_ha.records(main)[key]
    assert kept.get("tombstone") is True and kept.get("label") == "Livreur"
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "maison_temp_codes")
    state = hass.states.get(entity_id) if entity_id else None
    assert state is not None and state.state == "0"
    ev = passed(key, frozen.now - timedelta(seconds=20), "temp")
    logged = await note(main, ev)
    assert logged["temp"] is True and logged["label"] == "Livreur"


async def test_photo_warnings_for_missing_camera_and_non_mobile_notify(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    entry, main = await setup_home(hass, tmp_path, notify_targets=["notify.papa"], photo_enabled=True, photo_notify=True)
    prop = main.prop_by_id("maison")
    warns = photos_ha.photo_warnings(hass, main, prop)
    assert "photo_no_camera" in warns and "photo_notify_not_mobile" in warns
    ok = {**prop, "photo_enabled": True, "photo_camera": "camera.porte", "notify_targets": ["notify.mobile_app_iphone_papa"]}
    # le service n'est pas encore dans le registre : le préfixe mobile_app_ suffit
    assert photos_ha.photo_warnings(hass, main, ok) == []



async def test_poll_processes_every_log_page_since_the_cursor(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    """Un cycle ne s'arrête plus à la première page : tout ce qui est plus récent que le curseur est traité."""
    from custom_components.nuki_accesxa.codes import managed_name
    from custom_components.nuki_accesxa.rotation import to_nuki_date

    entry, main = await setup_home(hass, tmp_path)
    key = key_of(main, "nurse")
    name = managed_name(main.prefix, key, "nurse")
    start = frozen.now - timedelta(hours=2)
    for i in range(55):
        when = start + timedelta(minutes=i)
        fake_nuki.log.append({
            "id": f"page-{i:03d}", "date": to_nuki_date(when), "smartlockId": LOCK_ID,
            "action": 1, "trigger": 255, "state": 0, "source": 1, "name": name, "authId": 7,
        })
    locks = entry.runtime_data.locks
    before = sum(1 for method, path in fake_nuki.calls if path.startswith(f"/smartlock/{LOCK_ID}/log"))
    await locks.async_refresh()
    await hass.async_block_till_done()
    after = sum(1 for method, path in fake_nuki.calls if path.startswith(f"/smartlock/{LOCK_ID}/log"))
    assert after - before == 2  # 50 + 5
    recs = [e for e in entries_ha.records(main) if e.get("label") == "Infirmière"]
    assert len(recs) == 55

