"""Photo à chaque entrée : prise de vue, stockage privé, durée de conservation, diffusion authentifiée.

Confidentialité (option désactivée par défaut) :

* aucune photo dans ``/config/www`` ni dans une URL publique : le dossier par défaut est privé
  (``<config>/nuki_accesxa_photos``) et n'est servi que par une vue Home Assistant **authentifiée** ;
* les cartes et les notifications reçoivent un lien **signé** à durée courte (``authSig``), jamais un lien permanent ;
* chaque photo porte un identifiant aléatoire (80 bits) ; le nom du fichier ne révèle ni la personne ni l'heure ;
* conservation limitée (1 à 90 jours) : une purge supprime les fichiers expirés et les fichiers orphelins ;
* le stockage « média » met les photos dans le dossier média de Home Assistant (navigateur de médias).
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import (
    CONF_PHOTO_CAMERA, CONF_PHOTO_DELAY, CONF_PHOTO_ENABLED, CONF_PHOTO_NOTIFY, CONF_PHOTO_RETENTION, CONF_PHOTO_SOURCE, CONF_PHOTO_STORAGE,
    DEFAULT_PHOTO_DELAY, DEFAULT_PHOTO_RETENTION, DOMAIN, PHOTO_DIR, PHOTO_MAX_BYTES, PHOTO_RETENTIONS, PHOTO_URL,
)
from .homewatch import new_photo_id, orphan_files, parse_dt, photos_to_purge, valid_photo_id

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

_LOGGER = logging.getLogger(__name__)
FRIGATE_PLATFORM = "frigate"
FRIGATE_FRESH_S = 120  # un instantané Frigate plus ancien que 2 min n'est pas celui de cette entrée
SWEEP_EVERY = timedelta(minutes=30)


# --------------------------------------------------------------------------- réglages
def enabled(prop: dict[str, Any]) -> bool:
    return bool(prop.get(CONF_PHOTO_ENABLED)) and bool(prop.get(CONF_PHOTO_CAMERA))



def can_show_image(hass: HomeAssistant, service: str) -> bool:
    """Vrai si ce service notify peut afficher une image (appli compagnon, même renommée)."""
    from .notify_ha import is_companion
    return is_companion(hass, service)


def photo_warnings(hass: HomeAssistant, main: "NukiLocationCoordinator", prop: dict[str, Any]) -> list[str]:
    """Avertissements à afficher : photo sans caméra, cibles notify incapables d'afficher une image."""
    from .notify_ha import targets_of
    out: list[str] = []
    if prop.get(CONF_PHOTO_ENABLED) and not prop.get(CONF_PHOTO_CAMERA):
        out.append("photo_no_camera")
    if prop.get(CONF_PHOTO_ENABLED) and prop.get(CONF_PHOTO_NOTIFY, True):
        targets = targets_of(main, prop)
        if not targets:
            out.append("photo_no_notify_target")
        elif not any(can_show_image(hass, t) for t in targets):
            out.append("photo_notify_not_mobile")
    return out


def delay_s(prop: dict[str, Any]) -> int:
    try:
        return max(0, min(30, int(prop.get(CONF_PHOTO_DELAY, DEFAULT_PHOTO_DELAY))))
    except (TypeError, ValueError):
        return DEFAULT_PHOTO_DELAY


def retention_days(prop: dict[str, Any] | None) -> int:
    try:
        days = int((prop or {}).get(CONF_PHOTO_RETENTION, DEFAULT_PHOTO_RETENTION))
    except (TypeError, ValueError):
        return DEFAULT_PHOTO_RETENTION
    return days if days in PHOTO_RETENTIONS else DEFAULT_PHOTO_RETENTION


def photo_dir(hass: HomeAssistant, prop: dict[str, Any] | None = None) -> Path:
    """Dossier des photos : privé (par défaut) ou dossier média de Home Assistant."""
    if (prop or {}).get(CONF_PHOTO_STORAGE) == "media":
        local = hass.config.media_dirs.get("local") or next(iter(hass.config.media_dirs.values()), None)
        if local:
            return Path(local) / PHOTO_DIR
    return Path(hass.config.path(PHOTO_DIR))


def candidate_dirs(hass: HomeAssistant, main: NukiLocationCoordinator) -> list[Path]:
    """Tous les dossiers où une photo de cette entrée peut se trouver (le stockage a pu être changé)."""
    dirs = [photo_dir(hass, None)] + [photo_dir(hass, p) for p in main.properties]
    return list(dict.fromkeys(dirs))


def frigate_entities(hass: HomeAssistant, camera_entity: str | None) -> list[str]:
    """Entités ``image`` de Frigate de la même caméra (instantané du dernier objet), personne d'abord. Vide sinon."""
    if not camera_entity:
        return []
    registry = er.async_get(hass)
    cam = registry.async_get(camera_entity)
    if cam is None or cam.platform != FRIGATE_PLATFORM or not cam.device_id:
        return []
    images = [e for e in er.async_entries_for_device(registry, cam.device_id)
              if e.domain == "image" and e.platform == FRIGATE_PLATFORM and not e.disabled_by]
    images.sort(key=lambda e: (not e.entity_id.endswith("_person"), e.entity_id))
    return [e.entity_id for e in images]


def frigate_detected(hass: HomeAssistant, camera_entity: str | None) -> bool:
    return bool(frigate_entities(hass, camera_entity))


# --------------------------------------------------------------------------- prise de vue
async def _from_frigate(hass: HomeAssistant, camera_entity: str) -> bytes | None:
    from homeassistant.components import image  # import local : « image » reste facultatif

    now = dt_util.utcnow()
    for entity_id in frigate_entities(hass, camera_entity):
        state = hass.states.get(entity_id)
        stamp = parse_dt(state.state) if state is not None else None
        if stamp is None or abs((now - stamp).total_seconds()) > FRIGATE_FRESH_S:
            continue
        try:
            got = await image.async_get_image(hass, entity_id, timeout=10)
        except (HomeAssistantError, asyncio.TimeoutError, KeyError):
            continue
        if got.content:
            return got.content
    return None


async def _from_camera(hass: HomeAssistant, camera_entity: str) -> bytes | None:
    from homeassistant.components import camera  # import local : « camera » reste facultatif

    try:
        got = await camera.async_get_image(hass, camera_entity, timeout=10)
    except (HomeAssistantError, asyncio.TimeoutError):
        return None
    return got.content or None


async def async_snapshot(hass: HomeAssistant, prop: dict[str, Any]) -> tuple[bytes | None, str | None]:
    """Image de la caméra choisie : (octets, origine) ; origine = ``frigate`` ou ``camera``. Jamais d'exception."""
    cam = prop.get(CONF_PHOTO_CAMERA)
    if not cam:
        return None, None
    data: bytes | None = None
    source = None
    if prop.get(CONF_PHOTO_SOURCE) == "frigate":
        data, source = await _from_frigate(hass, cam), "frigate"
    if not data:
        data, source = await _from_camera(hass, cam), "camera"
    if not data or len(data) > PHOTO_MAX_BYTES:
        return None, None
    return data, source


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


async def async_store(hass: HomeAssistant, prop: dict[str, Any], data: bytes) -> str:
    """Enregistre la photo et retourne son identifiant (le fichier est ``<id>.jpg``)."""
    photo_id = new_photo_id()
    await hass.async_add_executor_job(_write, photo_dir(hass, prop) / f"{photo_id}.jpg", data)
    return photo_id


def _read(paths: list[Path]) -> bytes | None:
    for path in paths:
        try:
            return path.read_bytes()
        except OSError:
            continue
    return None


def _delete(paths: list[Path]) -> int:
    count = 0
    for path in paths:
        try:
            path.unlink()
            count += 1
        except OSError:
            continue
    return count


async def async_delete_photos(hass: HomeAssistant, main: NukiLocationCoordinator, photo_ids: list[str]) -> int:
    paths = [d / f"{pid}.jpg" for pid in photo_ids if valid_photo_id(pid) for d in candidate_dirs(hass, main)]
    return await hass.async_add_executor_job(_delete, paths)


def _rmtree(paths: list[Path]) -> None:
    import shutil

    for path in paths:
        shutil.rmtree(path, ignore_errors=True)


async def async_remove_files(hass: HomeAssistant) -> None:
    """Suppression de l'intégration : efface les dossiers de photos (le nôtre seulement : ``nuki_accesxa_photos``)."""
    dirs = [Path(hass.config.path(PHOTO_DIR))] + [Path(d) / PHOTO_DIR for d in hass.config.media_dirs.values()]
    await hass.async_add_executor_job(_rmtree, dirs)


# --------------------------------------------------------------------------- liens signés
def signed_url(hass: HomeAssistant, photo_id: str, minutes: int = 60) -> str | None:
    """Chemin signé et temporaire d'une photo (dans une connexion WebSocket : lié à l'utilisateur de la carte)."""
    if not valid_photo_id(photo_id):
        return None
    return async_sign_path(hass, PHOTO_URL.format(photo_id=photo_id), timedelta(minutes=minutes))


def notification_image_url(hass: HomeAssistant, photo_id: str, minutes: int = 60) -> str | None:
    """URL de la photo pour une notification de l'appli : chemin signé, absolu si Home Assistant a une URL."""
    path = signed_url(hass, photo_id, minutes)
    if not path:
        return None
    try:
        from homeassistant.helpers.network import get_url
        base = get_url(hass, prefer_external=True).rstrip("/")
    except Exception:  # noqa: BLE001 — pas d'URL externe : l'appli préfixe elle-même le chemin relatif
        return path
    return f"{base}{path}" if path.startswith("/") else path


# --------------------------------------------------------------------------- conservation
def _list_names(path: Path) -> list[str]:
    try:
        return [p.name for p in path.iterdir() if p.is_file()]
    except OSError:
        return []


async def async_sweep(main: NukiLocationCoordinator, now: datetime | None = None, *, force: bool = False) -> int:
    """Supprime les photos expirées (selon la durée de leur maison) puis les fichiers orphelins. Retourne le nombre supprimé."""
    now = now or dt_util.utcnow()
    last = parse_dt((main._stored.get("photo_sweep")))
    if not force and last is not None and now - last < SWEEP_EVERY:
        return 0
    main._stored["photo_sweep"] = now.isoformat()
    hass = main.hass
    entries: list[dict[str, Any]] = main._stored.setdefault("entries", [])
    doomed: list[str] = []
    for pid in {e.get("pid") for e in entries if e.get("photo")}:
        doomed += photos_to_purge([e for e in entries if e.get("pid") == pid], now, retention_days(main.prop_by_id(pid or "")))
    removed = 0
    if doomed:
        removed += await async_delete_photos(hass, main, doomed)
        gone = set(doomed)
        for e in entries:
            if e.get("photo") in gone:
                e["photo"] = None
        await main.async_save()
        main.async_update_listeners()
    known = [e["photo"] for e in entries if e.get("photo")]
    for directory in candidate_dirs(hass, main):
        names = await hass.async_add_executor_job(_list_names, directory)
        stale = orphan_files(names, known)
        if stale:
            removed += await hass.async_add_executor_job(_delete, [directory / n for n in stale])
    return removed


async def async_purge_all(main: NukiLocationCoordinator, property_id: str | None = None) -> int:
    """Supprime toutes les photos (d'une maison ou de toutes) : fichiers et références."""
    entries: list[dict[str, Any]] = main._stored.setdefault("entries", [])
    ids = [e["photo"] for e in entries if e.get("photo") and (property_id is None or e.get("pid") == property_id)]
    removed = await async_delete_photos(main.hass, main, ids)
    gone = set(ids)
    for e in entries:
        if e.get("photo") in gone:
            e["photo"] = None
    await main.async_save()
    main.async_update_listeners()
    return removed


# --------------------------------------------------------------------------- vue authentifiée
class PhotoView(HomeAssistantView):
    """``GET /api/nuki_accesxa/photo/<id>`` : authentification Home Assistant (jeton ou lien signé) obligatoire."""

    url = PHOTO_URL
    name = "api:nuki_accesxa:photo"
    requires_auth = True

    async def get(self, request: web.Request, photo_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        if not valid_photo_id(photo_id):
            raise web.HTTPNotFound
        mains = [e.runtime_data.main for e in hass.config_entries.async_entries(DOMAIN) if getattr(e, "runtime_data", None)]
        owner = next((m for m in mains if any(x.get("photo") == photo_id for x in m._stored.get("entries", []))), None)
        if owner is None:  # une photo inconnue ou déjà purgée n'est jamais servie
            raise web.HTTPNotFound
        data = await hass.async_add_executor_job(_read, [d / f"{photo_id}.jpg" for d in candidate_dirs(hass, owner)])
        if data is None:
            raise web.HTTPNotFound
        return web.Response(body=data, content_type="image/jpeg", headers={
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'", "Referrer-Policy": "no-referrer"})
