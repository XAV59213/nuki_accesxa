"""Diagnostics : données masquées (jeton, URL iCal, identifiants, noms, codes)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import (
    CONF_CALENDAR_ENTITIES, CONF_CHILD_MEMBERS, CONF_ICAL_URLS, CONF_LOCKS, CONF_NOTIFY_TARGETS, CONF_RETURN_SKIP,
    CONF_RETURN_WORKDAY, CONF_TOKEN, CONF_VACATION_KEEP, CONF_WELCOME_INSTRUCTIONS, CONF_WELCOME_TEMPLATE, CONF_WELCOME_WIFI,
)
from .data import NukiConfigEntry

TO_REDACT = {
    CONF_TOKEN, CONF_ICAL_URLS, CONF_CALENDAR_ENTITIES, CONF_LOCKS, "smartlock_id", "smartlock_ids",
    "id", "name", "property_id", "property_name", "reservation_key", "code", "notify_service",
    "log_id", "key", "latitude", "longitude", "email", "authId", "auth_id",
    "address", "location", "label", "members", "member", "member_name", "calendar_entity", "title_filter", "profile_id", "person", "links",
    "secret", "webhook_secret", "webhookUrl", "url", "ha_id", "nuki_id",
    "actor_name", "fingerprint_names", "email_masked", "account_user_id", "accountUserId", "fingerprints", "profile_key",
    # maison principale : enfants, services de notification, accès à garder, entités de jour off (noms et appareils personnels)
    CONF_NOTIFY_TARGETS, CONF_CHILD_MEMBERS, CONF_VACATION_KEEP, CONF_RETURN_SKIP, CONF_RETURN_WORKDAY, "return_schedule",
    # photos, nuit, bilan : caméra choisie et personnes silencieuses (entités personnelles)
    "photo_camera", "night_silent_persons",
    # message d'accueil : texte libre (adresse, instructions, Wi-Fi) saisi par l'utilisateur
    CONF_WELCOME_TEMPLATE, CONF_WELCOME_INSTRUCTIONS, CONF_WELCOME_WIFI,
}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: NukiConfigEntry) -> dict[str, Any]:
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    props: list[dict[str, Any]] = []
    for state in (main.data or {}).values():
        props.append({
            "reservations": len(state.reservations),
            "code_status": _count(state.code_status.values()),
            "real_arrivals": len(state.real_arrivals),
            "profiles": _count(v["status"] for v in state.profiles),
            "keypad_counts": list(state.keypad_counts.values()),
            "guard_blocked": state.pending_guard,
            "last_error": state.last_error,
            "auth_summaries": [
                {k: v for k, v in s.items() if k != "items"} for s in state.auth_summaries.values()
            ],
        })
    lock_info = [
        {"snapshot": {k: v for k, v in st.snapshot.items() if k not in ("smartlock_id", "name")},
         "recent_events": len(st.recent), "optimistic": st.optimistic, "error": st.error}
        for st in (locks.data or {}).values()
    ]
    return async_redact_data({
        "entry": {"data": dict(entry.data), "options": dict(entry.options)},
        "properties": props,
        "locks": lock_info,
        "account": dict(locks.account),
        "known_auth_counts": {k: len(v) for k, v in (main._stored.get("known_auth_ids") or {}).items()},
        "watch": {
            "entries": len(main._stored.get("entries") or []),
            "photos": sum(1 for e in (main._stored.get("entries") or []) if e.get("photo")),
            "battery_points": {k[-4:]: len(v.get("points") or []) for k, v in (main._stored.get("battery") or {}).items()},
            "reports_sent": len(main._stored.get("report") or {}),
        },
        "doorwatch": {"homes": len(main._stored.get("doorwatch") or {}),
                      "alerted": sum(1 for v in (main._stored.get("doorwatch") or {}).values() if (v.get("rec") or {}).get("alerted_at"))},
        "cleaner": {"homes": len(main._stored.get("cleaner") or {}),
                    "skipped": sum(len((v or {}).get("skipped") or []) for v in (main._stored.get("cleaner") or {}).values()),
                    "hourly_changes": len(main._cleaner_changes)},
        "imported": {"adoptions": len(main.adoptions), "history": len(main._stored.get("imported_history") or [])},
        "invalid_attempt_counts": {k: len(v) for k, v in (main._stored.get("invalid_attempts") or {}).items()},
        "update_interval": {"main": str(main.update_interval), "locks": str(locks.update_interval)},
        "webhook": ({k: v for k, v in main.webhook.as_dict().items() if k in ("status", "url_kind", "received", "rejected", "error")}
                    if main.webhook else None),
    }, TO_REDACT)


def _count(values: Any) -> dict[str, int]:
    out: dict[str, int] = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return out
