**🇬🇧 English** · [🇫🇷 Français](API_COVERAGE.md)

# Nuki Web API coverage

Source: the OpenAPI specification published by Nuki (`https://api.nuki.io`, 104 operations listed on 2026-12-05).
Statuses: **✅ used** (service, entity or sync cycle), **🔧 client only** (method present in `api.py`, not exposed),
**⛔ deliberately not covered**.

Reads on a real lock (`GET /smartlock`, `GET /smartlock/{id}/log`, `GET /smartlock/{id}/auth`) were verified read-only.
**No write (code, lock, unlock, configuration) has been executed on a real lock**: these calls are verified against a
local fake server (`tests/test_api*.py`).

## Locks — `smartlock`

| Operation | Status | Where |
|---|---|---|
| `GET /smartlock` | ✅ | config flow, lock coordinator (state, battery, Keypad 2, door sensor, paired Fob) |
| `GET /smartlock/{id}` | ✅ | lock coordinator, sensors (including `state.doorState`, `doorsensorBatteryCritical`, `config.fobPaired`) |
| `POST /smartlock/{id}/action` | ✅ | `lock_action` service, optional `lock` entity, cards (scope `smartlock.action`); **Opener**: `opener_action` service, RTO / continuous mode switches, strike button (actions 1, 2, 3, 6, 7; option off by default) |
| `POST /smartlock/{id}/action/{lock,unlock}` and `advanced` variants | ⛔ | `/action` covers these cases with options (`full_lock`, `force`) |
| `POST /smartlock/{id}/sync` | ✅ | `sync_lock` service |
| `POST /smartlock/{id}/config` | ✅ | `set_lock_config` service (validated fields, allow-list) |
| `POST /smartlock/{id}/advanced/config` | ✅ | `set_lock_config` service (`advanced_config`) |
| `POST /smartlock/{id}/advanced/openerconfig`, `…/smartdoorconfig` | ⛔ | writing the advanced Opener / Smart Door configuration is not covered (read through `GET /smartlock/{id}`) |
| `POST /smartlock/{id}/web/config`, `POST /bulk-web-config` | ⛔ | Nuki Web configuration, out of scope |
| `POST /smartlock/{id}/admin/pin` | ⛔ | sensitive data, never handled |
| `POST /smartlock/{id}`, `DELETE /smartlock/{id}` | ⛔ | rename / delete a lock: out of scope |

## Authorizations — `smartlock.auth`

| Operation | Status | Where |
|---|---|---|
| `GET /smartlock/{id}/auth` | ✅ | sync cycle (guest codes and profiles), `list_authorizations`, *Authorizations* tab, per-category sensors, detection of a **new authorization outside the integration** (`nuki_accesxa_unmanaged_auth_created`, identifiers remembered, no alert on the first cycle). Fields read: `id`, `type`, `name`, `enabled`, `remoteAllowed`, `lockCount`, `lastActiveDate`, `creationDate`, `allowedFromDate`, `allowedUntilDate`, `allowedWeekDays`, `allowedFromTime`, `allowedUntilTime`, `accountUserId`, `fingerprints` (the `code` is never exposed) |
| `GET /smartlock/{id}/auth/{id}` | ⛔ | the list is enough |
| `PUT /smartlock/{id}/auth` | ✅ | creation of Keypad codes (type 13): guests, profiles, `create_keypad_code`, temporary codes, **cleaning codes** (0.13). The body sends `remoteAllowed: false` (a Keypad code never needs remote opening). The call is **asynchronous** (204, the authorization shows up after ~16 s): the integration re-reads `GET …/auth` before declaring a code created and rolls back otherwise |
| `POST /smartlock/{id}/auth/{id}` | ✅ | update: dates, times, days, `enabled` (suspension), `update_authorization`. **Always a full body** (Nuki recommendation of 1 June 2026): `allowedFromDate`, `allowedUntilDate`, `allowedWeekDays`, `allowedFromTime`, `allowedUntilTime` plus `name`, `enabled`, `remoteAllowed`, taken from the current authorization (re-read if needed); the `code` is never sent back unless a change is requested; authorization not found → no write |
| `DELETE /smartlock/{id}/auth/{id}` | ✅ | deletion (departure, expiry, orphans), `delete_authorization`. **Verified**: Nuki may answer 204 without applying the deletion; the integration re-reads the list, keeps a failure counter (retry after 15 min, 30 min… at most 24 h, stored in `.storage`) and opens the “Code deletion not applied by Nuki” repair after 3 failures, cleared as soon as the authorization is gone |
| `GET /smartlock/auth/paged` | 🔧 | `async_get_auths_paged` method |
| `GET/PUT/POST/DELETE /smartlock/auth` (multi-lock) | ⛔ | one write per lock is enough and more readable |
| `PUT /smartlock/auth/advanced`, `POST …/auth/advanced/sharedkey` | ⛔ | shared keys: out of scope |

### Fingerprints (Keypad 2)

The Nuki Web API has **no "fingerprint" resource**: the Swagger only describes `SmartlockAuth.fingerprints` (type `object`,
no schema). Observed on 2026-12-06, read-only: the object is carried **only by type 13 authorizations (Keypad code)** and
maps each fingerprint's identifier to its name. There is no separate fingerprint list, no last use per fingerprint, and no
enabling, adding or deleting of a single fingerprint. An opening by fingerprint is recognized in the log (`source` = 2,
`state` 225 if refused). A refused code / fingerprint / badge carries `state` 224 / 225 / 226 (Swagger); on 2026-12-06, 400
log entries read read-only contained no refusal (all `state` 0). The integration therefore counts fingerprints per Keypad
code, displays them and attributes them to the log when possible.

Observed on a real account (counts only): 16 authorizations = 8 of type 0 (app accounts), 1 of type 2 (remote), 1 of
type 5 (NFC accessory, absent from the Swagger), 6 of type 13 of which 4 carry fingerprints (6 fingerprints in total);
`GET /account/user` returns 1 user. In the log, 30 entries out of 50 carry a `name` and only 1 out of 50 an `authId`:
attribution is therefore done by `authId` and, failing that, by `name`.

Constraints observed and taken into account:
- `SmartlockAuthCreate` has **no** `enabled` field: a suspended profile is never created; a profile that becomes
  suspended receives an `enabled=false` update (the code is kept for resumption).
- `SmartlockAuthUpdate` cannot erase a date: removing a profile's end date deletes then recreates the code.
- `PUT` and `DELETE` answer **204 with no body** and are asynchronous: a created code is visible after ≈ 16.5 s
  (observed 11.4 s: absent; 16.5 s: present); after `DELETE`, it is gone within ≈ 2 s. The integration waits with
  `async_wait_for_auth` and tracks pending creations so it never creates a duplicate.
- Authorization identifier to use: the string field `id` (24 hex), not the integer `authId`.
- Codes: 6 digits 1–9, not starting with `12`. Per-device limit from the `type` field of `GET /smartlock`: **200** on Smart Lock 3.0 / 4th / 5th generation (`type` 3, 4 and 5, software threshold 190, warning 180), **100** on Smart Lock 1.0 / 2.0 (`type` 0) and Opener (`type` 2) (threshold 95, warning 90); unknown type → 200. Source: [Nuki help, “Add & manage Keypad entry codes & fingerprints”, “Maximum number of users” table](https://help.nuki.io/hc/en-001/articles/5543038254353).
- `allowedWeekDays`: bitmask (Monday 64 … Sunday 1); `allowedFromTime` / `allowedUntilTime` in minutes since midnight.

### Door sensor

The Nuki Web API has **no "door sensor" resource**. The Swagger exposes `Smartlock.State.doorState` (0 unavailable / not
paired, 1 disabled, 2 closed, 3 open, 4 unknown, 5 calibrating, 16 uncalibrated, 240 removed) and
`doorsensorBatteryCritical`. Observed on 2026-12-06, read-only, on a real lock: `doorState` = 2 (closed, sensor **present
and paired**), `doorsensorBatteryCritical` = false. In 500 log entries: openings, closings and "door left open" alerts
(`action` 208, `ajarTimeout` read from the log). The API cannot tell an accessory sensor from a built-in one (Smart Lock
Pro 5).

Settings: `autoLock` / `autoLockTimeout` are read and written through `set_lock_config` (allow-list already in place).
For this lock the Web API has **no** `doorSensorEnabled` field, no sensitivity, no "door left open" delay to write, and no
doorbell suppression (the `doorbellSuppression` field is reserved for the Opener). The integration therefore adds no
configuration write beyond the existing guarded services.

### Remote (Fob, type 2)

A remote is a type 2 authorization (`enabled`, `name`, `lastActiveDate`, `lockCount`, `remoteAllowed`, optional schedule).
The API **does not expose the Fob's battery**. **Pairing is done on the lock** (Nuki app), not through the API.
`config.fobPaired` and `fobAction1/2/3` (0 none, 1 unlock, 2 lock, 3 lock'n'go, 4 intelligent) are readable; the Fob
actions are set through `set_lock_config`. Observed read-only: `fobPaired` true, one remote, actions 4/1/2. In 500 log
entries, no Fob `authId`: the log often carries `trigger` 2 (*button*) **without** a name or authorization, which does not
allow telling the lock body's button from the remote. The integration therefore detects a use mainly through `lastActiveDate`
(and `lockCount`) advancing between two cycles, and only attributes `actor_type=fob` to the log when `authId` matches a
type 2. A `trigger` 2 press without an authorization is classified `button`. Linking a remote to a profile (family, etc.)
is **local** (`link_fob`), never sent to Nuki.

### Imported profiles (existing authorizations)

`GET /smartlock/{id}/auth` is enough: every authorization not prefixed `NA-` (Keypad code type 13 with its `fingerprints`
dictionary, app account type 0, Fob type 2, NFC badge type 5) is presented as an "imported" profile (read-only). The last
use comes from `lastActiveDate` and from `GET /smartlock/{id}/log` lines carrying an `authId`. **Adoption** (profile type,
HA person) is local (`adopt_authorization`): no Nuki write, and the rotation (`PUT`/`DELETE /smartlock/{id}/auth`) only
targets `NA-…` names outside adopted authorizations.

### Nuki Opener (type 2) and other devices

`GET /smartlock` returns all the account's devices: 0 Smart Lock 1/2, 1 Box, 2 Opener, 3 Smart Door, 4 Smart Lock 3/4,
5 Smart Lock 5 / Pro. For an Opener, the integration reads `state.state` (0 untrained, 1 online, 3 Ring to Open active,
5 open, 7 opening, 253 booting), `state.mode` (3 = continuous mode), `state.ringToOpenEnd`, and ignores the battery
(powered by the intercom). Actions (`POST /smartlock/{id}/action`): 1 activate Ring to Open, 2 deactivate it, 3 open
(electric strike), 6/7 continuous mode on/off. In the log, `deviceType` 2 changes the meaning of the actions (1/2/3 = RTO
activated, deactivated, opening) and action 224 = **doorbell**; `openerLog` gives `flagDoorbellSuppression`, `activeRto`,
`activeCm` and the `source` (0 doorbell, 1 schedule, 2 app, 3 button, 4 Fob, 5 Bridge, 6 Keypad). Keypad codes (type 13) of
a Keypad paired with the Opener go through the same `…/auth` calls. Verified read-only on 2026-12-06: the test account
contains **no Opener** (a single device, of type 5) — Opener support is therefore verified against simulated data.

## Log — `smartlock.log`

| Operation | Status | Where |
|---|---|---|
| `GET /smartlock/{id}/log` | ✅ | activity, actual arrival, profile passages, **Keypad refusals** (`state` 224/225/226), **door** (actions 240 open, 241 closed, 208 left open, 209 inconsistency), **Opener doorbell** (action 224 with `deviceType` 2); `get_activity_log` (pagination by `id`, 50 entries per page) |
| `GET /smartlock/log` (all locks) | ⛔ | one read per lock is enough |

## Account, notifications, integrations

| Operation | Status | Where |
|---|---|---|
| `GET /account` | ✅ | "Account" sensor |
| `GET/PUT/POST/DELETE /notification…` (webhooks) | 🔧 | `async_get_notifications`, `async_create_webhook`, `async_delete_notification` methods; unused (webhooks require a public URL) |
| `GET/PUT/DELETE /api/decentralWebhook…` | ✅ (option) | real time: `async_get_decentral_webhooks`, `async_create_decentral_webhook`, `async_delete_decentral_webhook`; **requires the OAuth scope `webhook.decentral` (Nuki Advanced API)** — a plain API token receives 401 (verified read-only on 2026-12-06), the integration then stays on polling |
| `/api/key…` | ⛔ | advanced API key management |
| `GET /account/user` | ✅ | read-only account users (local name, masked e-mail, linked accesses), 1 call/h, *Authorizations* tab |
| `PUT /account/user`, `GET/POST/DELETE /account/user/{id}` | ⛔ | creating / editing / deleting users: high risk |
| `/account/*` (OTP, e-mail, password, sub-accounts) | ⛔ | account management: out of scope, high risk |
| `/address/*` (addresses, units, reservations, tokens) | ⛔ | Nuki Hospitality product, not concerned |
| `/opener/*`, `/service/*`, `/company` | ⛔ | catalogues and third-party services |

## Rate and errors
Limits stated by Nuki: ≈ 4 requests/s, 100/min, 1000/h. The integration spaces writes by 0.5 s, applies an exponential
backoff (cap 30 min) on HTTP 429 and honours `Retry-After`. 401 → reauth; 403 → missing scope; 426 → Nuki Web account to
upgrade; 423 → authorization locked by an operation in progress. Errors are translated; response bodies, the token and
codes are never logged.

## Decentral webhooks — details

Sources: the OpenAPI specification (`/api/decentralWebhook`, security `oauth2: [webhook.decentral]`) and Nuki's "Web API
Webhooks" guide. The `webhook.decentral` scope does not appear in the list of API token scopes (`account`,
`notification`, `smartlock`, `smartlock.readOnly`, `smartlock.action`, `smartlock.auth`, `smartlock.config`,
`smartlock.log`, `smartlock.create`): it is granted to **Nuki Advanced API** integrations through OAuth2 (*code* flow).

- Registration: `PUT /api/decentralWebhook` `{webhookUrl (https), webhookFeatures[]}` → `{id, secret, …}`.
- Features: `DEVICE_STATUS`, `DEVICE_MASTERDATA`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`, `ACCOUNT_USER`.
- Signature: `X-Nuki-Signature-SHA256` header = HMAC-SHA256 (hex) of the raw JSON body with `secret`.
- Authorization changes made in the app only arrive after the daily synchronization: polling stays.

Integration side: `webhook.py` (pure, tested with simulated signed messages) and `realtime.py` (Home Assistant receiver,
Nabu Casa cloudhook or external URL, "not authorized" repair, removal on disable / delete).
