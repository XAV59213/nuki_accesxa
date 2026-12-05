"""Constantes de l'intégration Nuki Gestion d'Accès HA."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "nuki_location"
NAME: Final = "Nuki Gestion d'Accès HA"

API_BASE_URL: Final = "https://api.nuki.io"

# Config entry
CONF_TOKEN: Final = "token"
CONF_PROPERTIES: Final = "properties"
CONF_PREFIX: Final = "prefix"
CONF_NOTIFY_SERVICE: Final = "notify_service"
CONF_SCAN_INTERVAL: Final = "scan_interval_minutes"

# Logement
CONF_PROP_ID: Final = "id"
CONF_PROP_NAME: Final = "name"
CONF_LOCKS: Final = "smartlock_ids"
CONF_SOURCES: Final = "sources"
CONF_ICAL_URLS: Final = "ical_urls"
CONF_CALENDAR_ENTITIES: Final = "calendar_entities"
CONF_CHECKIN: Final = "checkin_time"
CONF_CHECKOUT: Final = "checkout_time"
CONF_MARGIN_BEFORE: Final = "margin_before_min"
CONF_MARGIN_AFTER: Final = "margin_after_min"
CONF_CREATE_DAYS: Final = "create_days_before"
CONF_IGNORE_PATTERNS: Final = "ignore_patterns"

# Valeurs par défaut
DEFAULT_PREFIX: Final = "NL-"
DEFAULT_CHECKIN: Final = "16:00"
DEFAULT_CHECKOUT: Final = "10:00"
DEFAULT_MARGIN_BEFORE: Final = 30
DEFAULT_MARGIN_AFTER: Final = 30
DEFAULT_CREATE_DAYS: Final = 2
DEFAULT_SCAN_INTERVAL: Final = 15
DEFAULT_IGNORE_PATTERNS: Final = ("not available", "blocked", "indisponible", "bloqué")

# Nuki
AUTH_TYPE_KEYPAD_CODE: Final = 13
KEYPAD_CODE_LIMIT: Final = 200
# Garde-fou : on n'atteint jamais la limite matérielle
KEYPAD_CODE_SOFT_LIMIT: Final = 190
NUKI_NAME_MAX: Final = 32
CODE_LENGTH: Final = 6

# Événements HA
EVENT_ARRIVAL: Final = "nuki_location_arrival"
EVENT_DEPARTURE: Final = "nuki_location_departure"

# Services
SERVICE_REFRESH: Final = "refresh"
SERVICE_CLEANUP: Final = "cleanup_orphans"
SERVICE_REGENERATE: Final = "regenerate_code"
SERVICE_GET_CODE: Final = "get_code"

STORAGE_VERSION: Final = 1

# Propagation Nuki (observé le 05/12/2026 : PUT 204 puis visible à ~16,5 s ;
# DELETE 204 puis déjà absent au 1er contrôle à ~2 s).
AUTH_PROPAGATION_TIMEOUT: Final = 60
AUTH_PROPAGATION_INTERVAL: Final = 5
PENDING_TTL_SECONDS: Final = 600
