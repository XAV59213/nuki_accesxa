"""Constantes de l'intégration Nuki Accès XA."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "nuki_accesxa"
NAME: Final = "Nuki Accès XA"

API_BASE_URL: Final = "https://api.nuki.io"

# Config entry
CONF_TOKEN: Final = "token"
CONF_PROPERTIES: Final = "properties"
CONF_PREFIX: Final = "prefix"
CONF_NOTIFY_SERVICE: Final = "notify_service"
CONF_SCAN_INTERVAL: Final = "scan_interval_minutes"
CONF_ACTIVITY_INTERVAL: Final = "activity_interval_minutes"
CONF_ARRIVAL_INTERVAL: Final = "arrival_interval_minutes"
CONF_ENABLE_LOCK: Final = "enable_lock_entity"
CONF_OCCUPIED_MODE: Final = "occupied_mode"
CONF_SHOW_AUTH_NAMES: Final = "show_auth_names"
# Autorise l'intégration à activer / désactiver / supprimer les autorisations qu'elle n'a pas créées
# (comptes de l'appli, télécommandes, codes et empreintes existants). Désactivé par défaut.
CONF_MANAGE_EXISTING: Final = "manage_existing_auths"
# Présente les autorisations déjà posées chez Nuki (codes Keypad + empreintes, appli, Fob, badges) comme des
# profils « importés » (lecture seule, aucune création/suppression). Activé par défaut.
CONF_SHOW_IMPORTED: Final = "show_imported_profiles"
CONF_ALLOW_REVEAL: Final = "allow_code_reveal"  # afficher un code à la demande (administrateurs), activé par défaut
CONF_INVALID_THRESHOLD: Final = "invalid_code_threshold"
CONF_INVALID_WINDOW: Final = "invalid_code_window_minutes"
DEFAULT_INVALID_THRESHOLD: Final = 3
DEFAULT_INVALID_WINDOW: Final = 10
CONF_DOOR_OPEN_MINUTES: Final = "door_open_minutes"
DEFAULT_DOOR_OPEN_MINUTES: Final = 5
EXISTING_CHANGES_MAX: Final = 5  # modifications d'autorisations existantes par heure (garde-fou)
EXISTING_CHANGES_WINDOW: Final = 3600
ACCOUNT_USERS_REFRESH_MINUTES: Final = 60
# Opener : actions (RTO, mode continu, gâche) depuis Home Assistant — désactivé par défaut
CONF_ENABLE_OPENER: Final = "enable_opener_actions"
# Webhooks décentralisés Nuki (Advanced API requise) — désactivé par défaut
CONF_WEBHOOK_ENABLED: Final = "webhook_enabled"
CONF_WEBHOOK_SECRET: Final = "webhook_secret"  # secret saisi à la main (enregistrement fait ailleurs)

# Logement
CONF_RESIDENCE_TYPE: Final = "residence_type"
RESIDENCE_PRIMARY: Final = "primary"
RESIDENCE_RENTAL: Final = "rental"
CONF_PROFILES: Final = "profiles"
CONF_ADDRESS: Final = "address"
CONF_LOCATION: Final = "location"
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
CONF_TURNOVER: Final = "turnover"  # ménage entre deux séjours (voir cleaning.py)
CONF_PROFILE_DEVICES: Final = "profile_devices"  # appareils recevant les codes de profils (vide = tous)
# Résidence principale : personnes de la famille sans code Keypad, et alertes facultatives (vide = aucune)
CONF_FAMILY_MEMBERS: Final = "family_members"
CONF_HOUSEHOLD_NOTIFY: Final = "household_notify"
HOUSEHOLD_NOTIFY: Final = ("family_presence", "out_of_hours", "missed_visit")
# Fonctions de la maison principale (réglages par maison, dans l'entrée de logement)
CONF_NOTIFY_TARGETS: Final = "notify_targets"  # services notify.* (vide = service global)
# 1) Retour des enfants
CONF_CHILD_MEMBERS: Final = "child_members"  # entités person suivies comme « enfants »
CONF_RETURN_SCHEDULE: Final = "return_schedule"  # {"mon": "17:30", ...} (jours absents = aucun retour attendu)
CONF_RETURN_GRACE: Final = "return_grace_min"
CONF_RETURN_SKIP: Final = "return_skip_entity"  # actif = pas de retour attendu (vacances scolaires, jour off)
CONF_RETURN_WORKDAY: Final = "return_workday_entity"  # retour attendu seulement si actif (ex. binary_sensor.workday)
CONF_CHILD_NOTIFY_HOME: Final = "child_notify_home"
CONF_CHILD_NOTIFY_LATE: Final = "child_notify_late"
DEFAULT_RETURN_GRACE: Final = 30
DEFAULT_RETURN_EARLIEST: Final = "12:00"  # sans horaire du jour : un passage avant cette heure n'est pas un retour
RETURN_EARLY_MIN: Final = 120  # un passage jusqu'à 2 h avant l'heure prévue compte comme le retour
RETURN_LATE_WINDOW_MIN: Final = 180  # on n'alerte plus 3 h après la fin de la tolérance (redémarrage tardif)
# 2) Verrouillage quand tout le monde est parti
CONF_AUTOLOCK_DELAY: Final = "autolock_delay_min"
CONF_AUTOLOCK_VISITORS: Final = "autolock_skip_visitors"
CONF_AUTOLOCK_NOTIFY: Final = "autolock_notify"
DEFAULT_AUTOLOCK_DELAY: Final = 5
# 3) Code temporaire
CONF_TEMP_NOTIFY_USE: Final = "temp_notify_use"
TEMP_DURATIONS: Final = {"30m": 30, "1h": 60, "2h": 120, "4h": 240, "day": 1440}  # minutes
TEMP_SINGLE_USE_MAX_MIN: Final = 120  # « usage unique » : fenêtre courte (Nuki n'a pas de code à usage unique)
TEMP_PURGE_GRACE_MIN: Final = 2
TEMP_LABEL_MAX: Final = 40
# 4) Mode vacances
CONF_VACATION_KEEP: Final = "vacation_keep"  # identifiants de profils / d'autorisations adoptées à garder actifs
CONF_VACATION_FAMILY: Final = "vacation_include_family"
CONF_VACATION_NOTIFY: Final = "vacation_notify"
VACATION_BATCH: Final = 8  # codes suspendus / rétablis par minute (le débit de l'API Nuki est ménagé)

# 5) Photo à chaque entrée (facultatif, désactivé par défaut)
CONF_PHOTO_ENABLED: Final = "photo_enabled"
CONF_PHOTO_CAMERA: Final = "photo_camera"  # entité camera (n'importe laquelle : Frigate, Reolink, ONVIF…)
CONF_PHOTO_DELAY: Final = "photo_delay_s"
CONF_PHOTO_RETENTION: Final = "photo_retention_days"
CONF_PHOTO_SOURCE: Final = "photo_source"  # camera | frigate (instantané Frigate s'il est disponible)
CONF_PHOTO_STORAGE: Final = "photo_storage"  # config (dossier privé) | media (dossier média, via le navigateur de médias)
CONF_PHOTO_FAMILY: Final = "photo_family"  # photographier aussi les entrées de la famille
CONF_PHOTO_NOTIFY: Final = "photo_notify"  # notification avec la photo (sinon : photo seulement dans les cartes)
PHOTO_SOURCES: Final = ("camera", "frigate")
PHOTO_STORAGES: Final = ("config", "media")
PHOTO_RETENTIONS: Final = (1, 3, 7, 14, 30, 60, 90)
DEFAULT_PHOTO_DELAY: Final = 2
DEFAULT_PHOTO_RETENTION: Final = 7
PHOTO_MAX_BYTES: Final = 6_000_000
PHOTO_DIR: Final = "nuki_accesxa_photos"
PHOTO_URL: Final = "/api/nuki_accesxa/photo/{photo_id}"
ENTRIES_MAX: Final = 1500  # entrées d'accès conservées (bilan, photos, historique)
# 6) Sécurité de nuit
CONF_NIGHT_START: Final = "night_start"
CONF_NIGHT_END: Final = "night_end"
CONF_NIGHT_FAMILY: Final = "night_alert_family"  # alerter aussi pour les entrées de la famille
CONF_NIGHT_SILENT: Final = "night_silent_persons"  # personnes dont les entrées restent silencieuses la nuit
CONF_NIGHT_OPEN_MIN: Final = "night_door_open_min"
CONF_NIGHT_NOTIFY: Final = "night_notify"
DEFAULT_NIGHT_START: Final = "23:00"
DEFAULT_NIGHT_END: Final = "06:00"
DEFAULT_NIGHT_OPEN_MIN: Final = 10
# 7) Bilan de la semaine
CONF_REPORT_ENABLED: Final = "report_enabled"
CONF_REPORT_DAY: Final = "report_day"
CONF_REPORT_TIME: Final = "report_time"
CONF_REPORT_PERSISTENT: Final = "report_persistent"  # aussi une notification persistante dans Home Assistant
DEFAULT_REPORT_DAY: Final = "sun"
DEFAULT_REPORT_TIME: Final = "19:00"
# 8) Batterie anticipée
CONF_BATTERY_REMIND_DAYS: Final = "battery_remind_days"
CONF_BATTERY_WINDOW: Final = "battery_window_days"
DEFAULT_BATTERY_REMIND_DAYS: Final = 7
DEFAULT_BATTERY_WINDOW: Final = 60
BATTERY_REPLACE_PCT: Final = 15  # seuil de remplacement : « jours restants » = jusqu'à ce niveau
BATTERY_JUMP_PCT: Final = 10  # une remontée d'au moins 10 points = pile changée ou rechargée : la tendance repart de là
BATTERY_MIN_POINTS: Final = 5
BATTERY_MIN_SPAN_DAYS: Final = 3.0
BATTERY_MAX_DAYS: Final = 3650
BATTERY_POINTS_MAX: Final = 700

# 9) Porte restée ouverte (par maison, location comme maison principale)
CONF_DOOR_DELAY: Final = "door_left_open_min"  # délai avant l'alerte (défaut : réglage général « Porte ouverte (minutes) »)
CONF_DOOR_REMIND: Final = "door_remind_min"  # intervalle des rappels (0 = pas de rappel)
CONF_DOOR_REMIND_MAX: Final = "door_remind_max"  # rappels au plus par ouverture
CONF_DOOR_SNOOZE: Final = "door_snooze_min"  # durée du report (« Reporter »)
CONF_DOOR_STRONG: Final = "door_strong_alert"  # alerte renforcée (nuit, tout le monde parti, vacances, logement vide)
CONF_DOOR_STRONG_DELAY: Final = "door_strong_delay_min"  # délai raccourci quand l'alerte est renforcée
CONF_DOOR_NOTIFY: Final = "door_notify"
DEFAULT_DOOR_REMIND: Final = 10
DEFAULT_DOOR_REMIND_MAX: Final = 6
DEFAULT_DOOR_SNOOZE: Final = 30
DEFAULT_DOOR_STRONG_DELAY: Final = 2
DOOR_LEVELS: Final = ("alert", "strong")
DOOR_REASONS: Final = ("night", "away", "vacation", "vacant")
# 10) Code ménage automatique (locations) : un code par séjour, créé après le départ puis supprimé
CONF_CLEANER_ENABLED: Final = "cleaner_enabled"
CONF_CLEANER_AFTER: Final = "cleaner_after_min"  # début = départ + ce décalage
CONF_CLEANER_BEFORE: Final = "cleaner_before_min"  # fin = prochaine arrivée − cette marge
CONF_CLEANER_DEFAULT_HOURS: Final = "cleaner_default_hours"  # durée quand il n'y a pas de séjour suivant
CONF_CLEANER_MAX_HOURS: Final = "cleaner_max_hours"
CONF_CLEANER_NOTIFY: Final = "cleaner_notify"
DEFAULT_CLEANER_AFTER: Final = 30
DEFAULT_CLEANER_BEFORE: Final = 60
DEFAULT_CLEANER_DEFAULT_HOURS: Final = 4
DEFAULT_CLEANER_MAX_HOURS: Final = 12
CLEANER_MIN_MINUTES: Final = 15  # une fenêtre plus courte n'est pas créée (« trop courte »)
CLEANER_CHANGES_MAX: Final = 5  # écritures Nuki du ménage par heure (garde-fou, comme pour les accès existants)
CLEANER_CHANGES_WINDOW: Final = 3600
CLEANER_RETRY_SECONDS: Final = 300  # au plus une synchronisation anticipée toutes les 5 min par maison
# 11) Message d'accueil prêt (locations) : modèle par maison ; rien n'est jamais envoyé au voyageur
CONF_WELCOME_TEMPLATE: Final = "welcome_template"
CONF_WELCOME_INSTRUCTIONS: Final = "welcome_instructions"
CONF_WELCOME_WIFI: Final = "welcome_wifi"
CONF_WELCOME_GUESS_NAME: Final = "welcome_guess_name"  # prénom tiré du titre de l'événement de calendrier
WELCOME_TEMPLATE_MAX: Final = 2000
WELCOME_TEXT_MAX: Final = 600

# Valeurs par défaut
DEFAULT_PREFIX: Final = "NA-"
DEFAULT_CHECKIN: Final = "16:00"
DEFAULT_CHECKOUT: Final = "10:00"
DEFAULT_MARGIN_BEFORE: Final = 30
DEFAULT_MARGIN_AFTER: Final = 30
DEFAULT_CREATE_DAYS: Final = 2
DEFAULT_SCAN_INTERVAL: Final = 15
DEFAULT_ACTIVITY_INTERVAL: Final = 5
DEFAULT_ARRIVAL_INTERVAL: Final = 1
OCCUPIED_REAL: Final = "real"
OCCUPIED_CALENDAR: Final = "calendar"
DEFAULT_IGNORE_PATTERNS: Final = ("not available", "blocked", "indisponible", "bloqué")

# Nuki
AUTH_TYPE_KEYPAD_CODE: Final = 13
KEYPAD_CODE_LIMIT: Final = 200
# Garde-fou : on n'atteint jamais la limite matérielle
KEYPAD_CODE_SOFT_LIMIT: Final = 190
# Problème « limite proche » dans Réparations dès ce nombre de codes Keypad
KEYPAD_CODE_WARN: Final = 180
# Limites par appareil (Smart Lock 1.0/2.0 et Opener : 100 codes) : voir keypad_limits.py

# Réservation disparue du flux : synchronisations réussies consécutives avant de supprimer son code (option)
CONF_MISSING_SYNCS: Final = "missing_syncs_before_delete"
DEFAULT_MISSING_SYNCS: Final = 3
# Suppression acceptée (204) mais l'autorisation reste listée chez Nuki : nouvel essai après
# 15 min, 30 min, 1 h… (plafond 24 h) ; problème dans Réparations à partir du 3e échec
DELETE_RETRY_BASE_SECONDS: Final = 15 * 60
DELETE_RETRY_MAX_SECONDS: Final = 24 * 3600
DELETE_FAILS_FOR_ISSUE: Final = 3
NUKI_NAME_MAX: Final = 32
CODE_LENGTH: Final = 6

# Événements HA
EVENT_ARRIVAL: Final = "nuki_accesxa_arrival"
EVENT_DEPARTURE: Final = "nuki_accesxa_departure"
EVENT_GUEST_ARRIVED: Final = "nuki_accesxa_guest_arrived"
EVENT_ACTIVITY: Final = "nuki_accesxa_activity"
EVENT_PROFILE_ACCESS: Final = "nuki_accesxa_profile_access"
EVENT_CODE_CREATED: Final = "nuki_accesxa_code_created"
EVENT_INVALID_CODE: Final = "nuki_accesxa_invalid_code"
EVENT_UNMANAGED_AUTH: Final = "nuki_accesxa_unmanaged_auth_created"
EVENT_FOB_USED: Final = "nuki_accesxa_fob_used"
EVENT_DOOR_LEFT_OPEN: Final = "nuki_accesxa_door_left_open"
EVENT_NIGHT: Final = "nuki_accesxa_night"
EVENT_WEEKLY_REPORT: Final = "nuki_accesxa_weekly_report"
EVENT_BATTERY_FORECAST: Final = "nuki_accesxa_battery_forecast"
EVENT_DOOR_LOCKED_OPEN: Final = "nuki_accesxa_door_locked_open"
EVENT_RING: Final = "nuki_accesxa_ring"
EVENT_FAMILY_PRESENCE: Final = "nuki_accesxa_family_presence"
EVENT_HOUSEHOLD_ALERT: Final = "nuki_accesxa_household_alert"
EVENT_CHILD_HOME: Final = "nuki_accesxa_child_home"
EVENT_CHILD_LATE: Final = "nuki_accesxa_child_late"
EVENT_AUTO_LOCK: Final = "nuki_accesxa_auto_lock"
EVENT_TEMP_CODE: Final = "nuki_accesxa_temp_code"
EVENT_VACATION: Final = "nuki_accesxa_vacation"
EVENT_CLEANER: Final = "nuki_accesxa_cleaner_code"
MOBILE_ACTION_EVENT: Final = "mobile_app_notification_action"
ACTION_PREFIX: Final = "NAX|"  # identifiants d'actions des notifications interactives

# Services
SERVICE_REFRESH: Final = "refresh"
SERVICE_CLEANUP: Final = "cleanup_orphans"
SERVICE_REGENERATE: Final = "regenerate_code"
SERVICE_EARLY_CHECKOUT: Final = "early_checkout"
SERVICE_GET_CODE: Final = "get_code"
SERVICE_REVEAL_CODE: Final = "reveal_code"
SERVICE_LOCK_ACTION: Final = "lock_action"
SERVICE_GET_LOG: Final = "get_activity_log"
SERVICE_LIST_AUTHS: Final = "list_authorizations"
SERVICE_CREATE_CODE: Final = "create_keypad_code"
SERVICE_UPDATE_AUTH: Final = "update_authorization"
SERVICE_DELETE_AUTH: Final = "delete_authorization"
SERVICE_SET_CONFIG: Final = "set_lock_config"
SERVICE_SYNC: Final = "sync_lock"
SERVICE_ACCESS_INFO: Final = "get_access_info"
SERVICE_CREATE_PROFILE: Final = "create_profile"
SERVICE_UPDATE_PROFILE: Final = "update_profile"
SERVICE_DELETE_PROFILE: Final = "delete_profile"
SERVICE_SET_PROFILE_ENABLED: Final = "set_profile_enabled"
SERVICE_EXTEND_PROFILE: Final = "extend_profile_access"
SERVICE_LIST_PROFILES: Final = "list_profiles"
SERVICE_PROFILE_HISTORY: Final = "get_profile_history"
SERVICE_LINK_FOB: Final = "link_fob"
SERVICE_ADOPT_AUTH: Final = "adopt_authorization"
SERVICE_OPENER_ACTION: Final = "opener_action"
SERVICE_TEMP_CREATE: Final = "create_temporary_code"
SERVICE_TEMP_DELETE: Final = "delete_temporary_code"
SERVICE_VACATION: Final = "set_vacation_mode"
SERVICE_MARK_CHILD: Final = "mark_child_home"
SERVICE_SEND_REPORT: Final = "send_weekly_report"
SERVICE_DELETE_PHOTOS: Final = "delete_entry_photos"
SERVICE_ACK_DOOR: Final = "acknowledge_door_open"
SERVICE_CLEANER_REGEN: Final = "regenerate_cleaner_code"
SERVICE_CLEANER_SKIP: Final = "skip_cleaner_code"
SERVICE_WELCOME: Final = "render_welcome_message"
SERVICE_TEMP_RETRY: Final = "retry_temporary_code"
TEMP_TOMBSTONE_S: Final = 3 * 3600  # conservation après usage/échéance pour attribuer l'entrée
TEMP_SYNC_GRACE_S: Final = 180  # un ancien code sans contrôle n'est jugé « manquant » qu'après ce délai

CARD_URL_BASE: Final = "/nuki_accesxa_static"
CARD_FILES: Final = ("nuki-accesxa-map-lib.js", "nuki-accesxa-card.js", "nuki-accesxa-calendar-card.js", "nuki-accesxa-map-card.js", "nuki-accesxa-history-card.js", "nuki-accesxa-overview-card.js")
INTEGRATION_VERSION: Final = "0.16.0"
PROFILE_HISTORY_MAX: Final = 200
IMPORTED_HISTORY_MAX: Final = 300

STORAGE_VERSION: Final = 1

# Propagation Nuki (observé le 05/12/2026 : PUT 204 puis visible à ~16,5 s ;
# DELETE 204 puis déjà absent au 1er contrôle à ~2 s).
AUTH_PROPAGATION_TIMEOUT: Final = 60
AUTH_PROPAGATION_INTERVAL: Final = 5
PENDING_TTL_SECONDS: Final = 600

API_PAUSE: Final = 0.5  # s entre deux écritures Nuki (limite ≈ 4 req/s)
