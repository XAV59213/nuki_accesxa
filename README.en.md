[🇫🇷 Français](README.md) · **🇬🇧 English** · [🇩🇪 Deutsch](README.de.md) · [🇮🇹 Italiano](README.it.md) · [🇳🇱 Nederlands](README.nl.md)

![Nuki Accès XA — banner](docs/images/banner.jpg)

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz) [![Quality Scale self-assessment](https://img.shields.io/badge/Quality%20Scale%20(self--assessment)-48%20done%20%2F%200%20todo%20%2F%206%20exempt-blue)](custom_components/nuki_accesxa/quality_scale.yaml) [![Release](https://img.shields.io/github/v/release/XAV59213/nuki_accesxa?label=release)](https://github.com/XAV59213/nuki_accesxa/releases/latest) [![Downloads](https://img.shields.io/github/downloads/XAV59213/nuki_accesxa/total)](https://github.com/XAV59213/nuki_accesxa/releases) [![Hassfest](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/hassfest.yaml?branch=main&label=Hassfest&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/hassfest.yaml) [![HACS validation](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/validate.yaml?branch=main&label=HACS%20validation&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/validate.yaml) [![Tests](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/tests.yaml?branch=main&label=Tests&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/tests.yaml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Version](https://img.shields.io/badge/VERSION-0.16.4-blue)](CHANGELOG.md) [![Home Assistant](https://img.shields.io/badge/HOME%20ASSISTANT-%3E%3D2026.8.0-41BDF5.svg)](https://www.home-assistant.io) [![Discover my showcase](docs/badges/vitrine-badge-40.svg)](https://xav59213.github.io/) [![Discuss on Forum Domotique](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/) [![GitHub Stars](https://img.shields.io/github/stars/XAV59213/nuki_accesxa?style=social)](https://github.com/XAV59213/nuki_accesxa/stargazers)

[![Discuss on Forum Domotique](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/)

[![Buy Me A Coffee](https://img.buymeacoffee.com/button-api/?text=xav59213&emoji=&slug=xav59213&button_colour=5F7FFF&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)](https://www.buymeacoffee.com/xav59213)

<!-- ha-marketplace:exclude-start -->
## Via HACS (recommended)

> [!NOTE]
> The integration is available in the **HACS default list**. It is a community integration: it is not part of the official Home Assistant integrations (Marketplace / core).

1. Open **HACS** and search for **Nuki Accès XA**.
2. **Download** it, then restart Home Assistant.
3. **Settings → Devices & services → Add integration → Nuki Accès XA**.

[![Open the repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=XAV59213&repository=nuki_accesxa&category=integration)

[![Set up the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=nuki_accesxa)

**Manual installation**: copy `custom_components/nuki_accesxa` into `config/custom_components/`, then restart.
<!-- ha-marketplace:exclude-end -->

# Nuki Accès XA

<img src="docs/images/logo.png" alt="Nuki Accès XA logo" height="72">

**Home Assistant** integration to manage the **Nuki Keypad codes** of a **main residence** and of **rental properties**,
with a **Nuki Smart Lock Pro (5th generation)** and a **Keypad 2 NFC**, through the Nuki Web API.

**Current version:** 0.16.4 · Home Assistant **2026.8.0+** · MIT licence

> Independent project, not affiliated with Nuki Home Solutions. "Nuki" is a trademark of its owner.
> Used on a real Smart Lock Pro. The repository's automated tests still run in simulation: see [Verification status](#verification-status).

## Compatible hardware

| Nuki Smart Lock Pro (5th generation) | Nuki Keypad 2 NFC |
|:---:|:---:|
| <img src="docs/images/smart-lock-pro.png" alt="Nuki Smart Lock Pro 5th generation" width="260"> | <img src="docs/images/keypad-2-nfc.png" alt="Nuki Keypad 2 NFC" width="260"> |
| [Product page](https://nuki.io/en/products/smart-lock-pro-5th-gen) | [Product page](https://nuki.io/en/products/keypad-2-nfc) |

*Images © Nuki Home Solutions.* The Smart Lock Pro has built-in Wi-Fi: no Bridge is needed for the Nuki Web API.
The other devices of the account are supported too: Smart Lock 1/2/3/4/5, Smart Door and **Nuki Opener**
(intercom: Ring to Open, continuous mode, doorbell, Keypad codes). Only **Keypad codes** are created and deleted.

## Features

| Area | What it does |
|---|---|
| Two property types | **Primary home** (family, carers, friends, services: presence, last opening, access plan) or **Rental** (stays + profiles), chosen per property, changeable later without orphan entities |
| Guest codes | One 6-digit Keypad code per stay, created a few days ahead, valid from arrival to departure (with margins), deleted afterwards |
| Access profiles | Cleaning, doctor, nurse, caretaker, friends, family, custom: days, time windows, dates, HA calendar (with a **fixed code** between events and an **event title filter**) |
| Family | One code **per member** (`person` entities), assigned **locally only**, optional mobile notification |
| Suspension | Enable/suspend/delete a profile from the options, a service, a switch or the card |
| Passages | Who came in and when (profiles); **actual arrival** of a guest at the first opening; local history |
| Address and map | Address + coordinates per property (`zone.home` by default), Google Maps / Waze / Apple Maps links, Leaflet map |
| Lock | State, door (paired sensor), battery, Keypad, remotes, mode, connection, firmware, activity log; **optional** `lock` entity |
| Nuki Web API | Full coverage through services: see [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) |
| All authorizations | App accounts, Keypad codes, **fingerprints** (as a property of a Keypad code), **remotes (Fob)** and NFC badges, Nuki Web account users, listed **read-only** by default (*Authorizations* tab of the card) |
| Français / English / Deutsch / Italiano / Nederlands | Interface, cards and notifications in **five languages** (Home Assistant language), blueprints bilingual French / English plus German, Italian and Dutch versions; French README: [README.md](README.md) |
| Lovelace cards | Five cards with a visual editor: main (*Authorizations* tab), calendar, geographic map, passage history, overview (Status page) |
| Cleaning between stays | The cleaning profile code is scheduled automatically **from departure (+ delay) to the next arrival**, with a latest end time, a maximum duration and a "no next stay" case |
| Nuki Opener | States (online, Ring to Open, continuous mode), **doorbell** (with ring suppression) from the log, RTO / continuous mode / strike actions **behind an option**, profile Keypad codes on the Opener |
| Real time (option) | Signed **Nuki webhook** receiver (Nabu Casa or external URL), longer polling while they arrive; requires a **Nuki Advanced API** integration — see [Real time](#real-time-nuki-webhooks) |
| Blueprints | Low battery, welcome message (and **cleaner** between two stays), access end reminder, refused Keypad attempts, new authorization outside the integration, door left open, door open while locked, remote used, **Opener doorbell** |
| Home watch | **Photo on every entry** (any camera, Frigate optional, private storage), **night security**, **weekly report**, **predictive battery** (primary home) — see [Primary-home watch](#primary-home-watch) |
| Assist | A "Summary (Assist)" sensor with a ready-to-read sentence for voice |
| Security | Token never logged, no person's name sent to Nuki, masked diagnostics, PIN readable by an administrator only |

## Requirements

- A **Nuki Web** account and an **API token** (web.nuki.io → API → API tokens). Scopes: `smartlock`, `smartlock.auth`,
  `smartlock.log`. **`smartlock.action`** only if you enable the `lock` entity or the `lock_action` service.
- A Smart Lock Pro 5 (or a compatible lock) with a paired **Keypad 2 NFC**.
- For a rental: a **Home Assistant calendar** (Airbnb, Booking, Google Calendar, CalDAV…) or an iCal URL.

## Setup

1. Paste the token. The integration lists your locks.
2. **Property type**: *Primary home* or *Rental*. Give it a name, choose the lock(s), then (rental) the source
   calendar. Address and location are optional.
3. Add more properties or access profiles, then finish.

The type is set **per property**. For different types depending on the lock (for example the house door as a main
residence and the holiday-home door as a rental), create **one property per lock**.

### Several properties on one lock

This is **supported**: each property keeps its own stays, profiles and codes (distinct `NA-…` names), and the limit of
190 codes applies to the whole lock. Two simple rules:

- **never declare the same calendar** in two properties of the same lock (the stay would receive two codes);
- for a house lived in all year round, a single property is enough: do not add a "test" property on the same door.

When you pick a lock already used by another property, the form **warns you once**; submit again to confirm. The entities
of a property or lock removed from the configuration are **removed from the registry automatically** on reload (no more
orphan "unavailable" entities).

### Calendar unreachable: guided repair

If a property's booking source stops answering, no code is touched and a **repair** appears
(*Settings → System → Repairs*). The **Fix** button opens a wizard where you can pick another Home Assistant calendar or
another iCal URL for that property; the integration then reloads by itself.

### Attach a calendar or an iCal URL (guided import)

*Options → Attach a calendar / iCal URL*: pick a rental property, then the Home Assistant calendar and/or the iCal URL to
add. The source is **read once, read-only**, before anything changes; the assistant then shows a **preview** (number of
stays, dates and nights of the next ones) and lets you *Attach this source* or change it. An unreadable or already attached
source is refused with a clear message. The preview **never** shows a guest name or an event title, and nothing is written
at Nuki during the assistant.

### Languages

**Supported languages: Français, English, Deutsch, Italiano, Nederlands.** The setup wizard, entities, states, repairs, actions, Lovelace
cards and notifications are available in these five languages; blueprints come bilingual French / English and, in separate files, in German, Italian and Dutch. The language
follows Home Assistant's (other languages fall back to English); card dates
follow your region and the 12 h / 24 h format of your profile. Notifications sent by the integration use Home Assistant's
language; each blueprint offers a *Message language* input (French by default). This guide also exists in [French](README.md),
[German](README.de.md), [Italian](README.it.md) and [Dutch](README.nl.md).

### Choosing the booking source

Home Assistant can read calendars, so the integration takes the calendar of your choice:

- Airbnb, Booking, VRBO… export an **iCal** link: add it to Home Assistant with the **Remote Calendar** integration, then
  pick the `calendar.*` entity it creates.
- Google Calendar, CalDAV, Microsoft 365…: pick the `calendar.*` entity directly.
- Otherwise, paste an iCal URL into the integration.

Events named "Not available", "Blocked", "Indisponible" or "Bloqué" are ignored (blocked days, not stays).

## Scenario 1 — Primary home

You live in the property, no bookings: only **profiles** are used.

1. Add the property as a *Primary home* (the location is `zone.home`).
2. Create profiles (options → *Add an access profile*):
   - **Cleaning**: Tuesday and Friday, 09:00–12:00;
   - **Nurse**: every day, 07:00–08:00;
   - **Family**: select the relevant `person` entities, each one gets their own code.
3. The code is only active within its window. A passage is notified and recorded in the history.
4. On holiday? A switch *suspends* the profile without losing its code; it comes back with one click.

## Scenario 2 — Rental

1. Add the property as a *Rental* with its calendar, the default check-in/check-out times (16:00 / 10:00), the
   margins (30 min before/after) and the number of days before arrival to create the code (2).
   Between two consecutive stays the margins are bounded: if they overlap, the gap between departure and arrival is split
   in the middle, so the old and the new code are never valid at the same time.
2. Fill in the property's **address** and **coordinates** for the welcome message.
3. Each stay generates a code; at arrival the `nuki_accesxa_arrival` event is fired, at the first opening with the code
   `nuki_accesxa_guest_arrived` (actual arrival), at departure `nuki_accesxa_departure`, and the code is deleted.
4. Add a **Cleaning** profile *driven by a calendar*: it is only active during the events of that calendar (for example
   the cleaning slot between two stays).

## Primary home: family, carers, friends and services

A **primary home** has no stays, guests or bookings. Instead the integration shows **who is at home**, **who came by** and **what is
planned today** for the profiles attached to this home: **Family**, **Carers** (doctor, nurse), **Friends**, **Services** (cleaning,
caretaker) and **Other** (custom). The two types are clearly distinct:

| | 🏠 Primary home | 🧳 Rental |
|---|---|---|
| Card badge, device model | house with heart, green, “Primary home” | suitcase, orange, “Rental” |
| Property entities | Family presence, Someone home, Last opened by / at, one presence per member, Access plan | Occupancy, Next arrival, Actual arrival, Current stay, Stay state, Occupied, Reservations |
| Main card | groups (Family, Carers, Friends, Services), visits planned today, existing accesses to attach | current or next stay, stay code |
| Calendar | **Access plan** (month and week) | **Stays** as bands |
| Optional notifications | member arrives / leaves, passage outside the slot, missed visit | arrivals, departures, cleaning |
| Blueprints | *Primary home* tag | *Rental* tag; *All types* for the others |

![Primary home — demonstration data](docs/images/maison-principale-light.png)

**Who counts as “at home”.** A family member linked to a `person` entity is home when that entity is `home`. For the others (nurse,
cleaning, friends…) Nuki does not report leaving: “on site” is an **estimate** from the last Keypad or fingerprint passage, bounded by
the end of the slot. No code and no Nuki name ever appears.

**What the card follows.** It is driven by the profiles **attached to the selected home**: profiles created here and existing accesses
that were **adopted** (see *Existing accesses imported as profiles*), not those of another home sharing the lock. An empty group is
hidden; adding, removing or attaching a profile updates the card without a reload. Each profile shows its presence, last passage,
today's slots, the week's visits, the code eye (administrator, option on) and quick actions: suspend / resume the code, extend an
access by 1 or 7 days (`extend_profile_access`). Existing accesses not yet attached stay in a collapsed “to attach” list.

### Changing a property's type

*Settings → Devices & services → Nuki Accès XA → Configure → **Change a property's type (rental ↔ primary home)***, choose the property,
then **Primary home** (or **Rental**) and confirm. When a property is created, the type is asked **first**, with an explanation of each
choice.

The **current type is preselected**: confirming without changing has no effect (a message says so). In the device list, “Primary home” /
“Rental” only appears on **properties**; the account is “Nuki Web account” and the lock shows its real model (e.g. “Smart Lock Pro (5th gen)”).

- Entities specific to the old type are **removed from the registry** (no orphans); those of the new type are created.
- Rental → primary home: bookings are no longer read; guest codes managed by the integration are deleted on the next cycle (the
  confirmation says so). Calendars and times are kept if you switch back to *Rental*.
- Primary home → rental: profiles stay; then set a calendar or an iCal URL.

The **Family members without a Keypad code** field (`person` entities) feeds presence; **Home alerts** optionally enables member arrival / departure,
passage outside the slot and missed visit (everything is **off by default**). Each profile keeps its own passage-notification option.

### Access plan

For a primary home the calendar card shows the **Access plan** instead of stays: recurring slots of the attached profiles (coloured by
group), **actual passages** from the log, **missed** visits (✗) and **out-of-slot** passages (⚠). **Month** and **week** views;
`mode: auto` (default), `stays` or `plan`. The `calendar` entity *Access plan* exposes the same slots to Home Assistant. Nuki enforces
slots server-side, so an out-of-slot passage is rare (e.g. a badly configured adopted access).

![Access plan — demonstration data](docs/images/planning-acces-light.png)

## Primary home features

Four complementary features, reserved for **primary homes** (Options → *Primary home features*: pick the home, then the feature). They rely on the
Nuki Web API and on `person` entity presence; no code and no name ever appears in states, attributes, logs, events, notifications or diagnostics.

![Primary home: children, auto-lock, temporary code, vacation — fictitious data](docs/images/maison-fonctions-light.png)

### Children coming home

Pick the **children** (`person` entities, already family members) and the **expected return time per weekday** (e.g. Mon, Tue, Thu, Fri 17:30,
Wed 12:30) with a **grace period**. A return is recognised from the child's **Keypad code**, **fingerprint**, **fob** or **app** (access linked to the person),
otherwise from their **presence arriving** home; a morning pass is not a return. Each return fires the `nuki_accesxa_child_home` event and a notification. Past the
expected time plus the grace period with no return: `nuki_accesxa_child_late` event and an alert (once a day, never late after a restart). You can pick an entity that
**skips** the day (school holidays, day off, a calendar) or a "workday" entity; notify services are configurable (**Mark as home** and **OK** buttons in the mobile app).
Entities: a *home today* `binary_sensor` and a *last return* `sensor` per child. The `mark_child_home` service declares a return by hand.

### Lock when everyone has left

When family presence drops to **zero** for the chosen delay (5 min by default) and the lock is **unlocked**, it is **locked** (Nuki "lock" action, never "unlock") and you are
notified. If the door sensor says the **door is open**, nothing is locked: a "door left open" alert is sent instead (with a **Lock now** button). Option: do not lock when a
**visitor** (nurse, cleaner…) is **estimated** to be inside. A **switch per home** (*Auto-lock when everyone is away*, off by default) enables the feature; unknown presence never
causes a lock. The integration **never unlocks** automatically; an Opener is not concerned.

### One-click temporary code

The `create_temporary_code` service (or the card button) creates a **`NA-TMP-…`** code for **30 min, 1 h, 2 h, 4 h or 1 day**, with a local **label** (Courier, Craftsman, Visit…) that is never
sent to Nuki. The **code is only returned to an administrator user** (service response, when code display is enabled): the card shows it **once** in a dialog with **Copy** and **Share**, then wipes it
(2 min at most). The code is **deleted automatically** at expiry (+ 2 min), the **single use** option limits the window to 2 h and deletes the code at the **first detected pass** (see limits below), and a
notification tells you about the first use. The *Doorbell ring* blueprint can offer a **Create a 2 h code** button (actionable notification): the code is never in the notification, you read it in the card. The
soft cap of **190 Keypad codes** per lock is respected. Entity: a *Temporary codes* `sensor` (count).

**Never « Active » without a real code on Nuki (0.13.0).** A code only shows *Active* if its authorization really exists on the lock: creation is **cancelled with a clear
error** if no lock is configured or if the authorization does not appear in time (warning in the log, without the code); the state is cross-checked every cycle against Nuki's
authorizations (*Pending* while syncing, *Error: not created on Nuki* otherwise). A ghost code raises a **repair**, a notification (no code) and the `missing` event; the card offers
**Retry** (`retry_temporary_code` action) or **Delete**.

![Temporary code in error: not created on Nuki — demo data](docs/images/code-temporaire-erreur-light.png)

![Temporary code shown once — fictitious code](docs/images/code-temporaire-light.png)

### Vacation mode

A **switch per home** (*Vacation mode*) or the `set_vacation_mode` service **suspends** (disables, never deletes) the non-family profile codes and the **adopted** Keypad codes, except a **keep list** (caretaker, neighbour);
family codes can be included as an option. Start and end dates are optional: without dates it is manual. The card asks for a **confirmation** with a preview (`dry_run`), shows a **badge** (card and overview), and at the end
**restores exactly the previous state** (what was already suspended stays so). The state **survives restarts**. Non-adopted Nuki accesses are **never touched**; adopted accesses are only changed when the option
*Allow … existing authorizations* is on, and follow the **5-changes-per-hour guard**: a large set is processed **in batches** over several hours (the card shows the estimated delay), never exceeding the limit silently.

![Vacation mode confirmation with preview — fictitious data](docs/images/mode-vacances-light.png)

**Limits to know.** Nuki has **no single-use code**: "single use" = short window + deletion at the first pass read from the log (at polling pace, near real time with webhooks). A visitor's presence is an **estimate**. Return times are **shared** by the children of a home.

## Primary-home watch

Four watch features, reserved for **primary homes** (Options → *Primary home features*: *Photo on every entry*, *Night security*,
*Weekly report*, *Predictive battery*). Everything is **off by default** (except the passive battery estimate). No code, guest name or Nuki name
appears in states, attributes, logs, events, notifications or diagnostics: only **profile labels** (Family, Nurse…) are used.

![Photos, night security, weekly report and predictive battery — fictitious data](docs/images/veille-photos-nuit-bilan-light.png)

### Photo on every entry

Per home, choose **a camera** (any Home Assistant `camera` entity: Frigate, Reolink, ONVIF…; Frigate is not required) and a **delay** (2 s by default, so the person is in view).
On every **identified entry** (a profile's code or fingerprint, a family member, a temporary code, an adopted access or a linked fob), the integration takes a snapshot, stores it in a **private folder** and:

- attaches the photo to the **notification** (mobile app: `data.image` + attachment); one notification per entry (the photo and the night alert are merged);
- shows a **thumbnail** in the *History* card and in the main card activity (administrators only);
- when the **Frigate** integration is present and *Source: Frigate* is chosen, uses the recent snapshot of the camera's Frigate `image` entity (`person` first),
  **otherwise** falls back to `camera.snapshot`. The **Frigate video clip is not supported** (snapshot only).

Settings: enable (**off by default**), camera, delay, **retention** (1, 3, 7, 14, 30, 60 or 90 days; 7 by default), source, storage, also photograph the family, notification with photo.
Entries of an **unknown** access (no profile, temporary code or adopted access) are photographed **at night only**. Rental guest stays are not recorded.

**Photo privacy.**

- **Private** storage: `<config>/nuki_accesxa_photos/` (never `/config/www`, so never served without authentication) or, optionally, `<media>/nuki_accesxa_photos/` — in that case the
  files are **visible in Home Assistant's media browser** to its users.
- Files are named with a **random 80-bit identifier**; the `/api/nuki_accesxa/photo/<id>` address **requires Home Assistant authentication**, or a short-lived **signed link**
  (24 h in notifications, 60 min in the cards, administrators only). No photo is reachable at a public address without a token.
- **Automatic cleanup** per the retention period (sweep every 30 min: expired photos and orphan files); `delete_entry_photos` service to erase everything;
  photos are **deleted** when the integration is removed. Diagnostics only show **counts**.
- Remember to inform the people concerned (signage, GDPR): that is up to you.

### Night security

A **switch per home** (*Night mode*, **off by default**) and a **night window** (23:00 → 06:00 by default, crossing midnight). At the **start of the night**, once per night:

- lock **unlocked** and door **closed** (or no door sensor) → the integration **locks** (only the *lock* action is sent); failure → alert;
- door **open** → "door open" alert (the lock is not touched);
- **never an automatic unlock**.

During the night: alert on **every entry** (who, when, photo if enabled); the **family** is optional and can be **silenced person by person**. A **critical** alert
(iOS: *critical* interruption level; Android: `alarm_stream` channel) is sent when the door stays open more than **N minutes** (10 by default), **once per opening** — this needs a Nuki **door sensor**.
`nuki_accesxa_night` event (`entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`) and a 🏠 *Night security* blueprint (light, siren, camera, message…).

### Weekly report

Configurable day and time (**Sunday 19:00** by default, **off by default**); catch-up the same day if Home Assistant was down. The report covers the last 7 days: entries per **group**
(family, carers, friends, unknown…) and per profile, care visits **done / planned / missed** (a slot only counts once finished, +30 min grace), **out-of-hours** entries, **night** entries, temporary codes **created**
and **used**, **battery** state. It is sent as a notification (and optionally as a **persistent notification**), published through the `nuki_accesxa_weekly_report` event, summarised by the *Weekly report* (send date, `report` attribute)
and *Entries (7 days)* sensors, and shown in the main card (preview + *Send now* button). `send_weekly_report` service (administrator; optional `property_id`) which returns the report. **Profile labels and counters only.**

### Predictive battery

The integration keeps the history of the **lock's battery percentage** (up to 120 days; no reading while charging) and estimates by **linear regression** (window adjustable from 30 to 90 days, 60 by default)
when it will reach the **replacement threshold (15 %)**. (Diagnostic) sensors *Battery days left (estimated)* and *Battery replacement (estimated)* (date). A **battery swap** (a jump of at least 10 points) **resets the trend**;
with **fewer than 5 readings or less than 3 days** of history, or no measurable decrease, the state is **unknown** (`reason` attribute). A **reminder** N days before (7 by default, at most every 3 days, `nuki_accesxa_battery_forecast` event) and a Home Assistant
**repair** when the battery is critical. Settings come from the lock's first primary home.

**Keypad limit.** The Nuki API gives **no Keypad percentage**, only the *critical* flag: there is therefore **no estimate for the Keypad**, only the alert (notification, repair, chip) when it becomes critical.

## Access profiles

| Type | Nuki prefix | Typical use |
|---|---|---|
| Cleaning | `NA-MEN-` | weekly slots |
| Doctor | `NA-MED-` | one-off visits |
| Nurse | `NA-INF-` | every day, short window |
| Caretaker | `NA-GAR-` | extended access, supervision |
| Friends | `NA-AMI-` | given period |
| Family | `NA-FAM-` | one code per person |
| Custom | `NA-PER-` | everything else |
| *(guest)* | `NA-VOY-` | a rental stay |

The name sent to Nuki is `NA-<TYPE>-<8 hexadecimal characters>`: **no label, name or address ever leaves Home Assistant**.

- **Scheduling**: weekdays, time window, optional start/end dates, or events of an HA calendar
  (see [Calendar-driven profile](#calendar-driven-profile-fixed-code-for-neighbours-a-pet-sitter-visitors)).
- **Suspension**: the code is disabled at Nuki but kept; a suspended profile without a code is not created.
- **Deletion**: the code is deleted at Nuki. A removed date triggers a rebuild (delete then recreate, same code) because the
  API cannot erase a date.
- **History**: every successful passage is recorded locally (last 200) and fires `nuki_accesxa_profile_access`.
- **Limit**: at most 190 Keypad codes (the hardware accepts 200); beyond that, creations are deferred and a repair is
  raised.
- **Devices**: per property, choose which locks / Openers receive the profile codes (*Options → Cleaning between stays &
  devices*). By default all the property's devices; profile codes are removed from unchecked devices.

### Calendar-driven profile: fixed code for neighbours, a pet sitter, visitors

*Options → Add an access profile* (or *Edit / suspend a profile*), field **Schedule from a calendar**: the profile follows a Home Assistant calendar
(local calendar, Google Calendar, CalDAV, remote iCal…). The code is created a few days before the current or next event ("Create the code N days before",
2 by default), is valid from the start to the end of the event (an all-day event covers the full days), and then, **by default, it is deleted**: every event
gets a **new code**. Two options (both need a calendar):

| Option | Effect |
|---|---|
| **Keep the same code between events** (`keep_code`) | With no event, the code is **disabled at Nuki, never deleted**, and kept in Home Assistant. At the next event (inside the creation window) it is **re-enabled with the same code** and that event's dates. Ideal for neighbours or regular visitors. |
| **Event title filter** (`title_filter`) | Only events whose **title contains** this word or text (upper/lower case ignored) count for this profile, so one shared calendar can serve several profiles. Empty = every event. The title stays in Home Assistant: it is never sent to Nuki. |

- **Status shown** (card, *Access …* sensor) for a fixed code: **Waiting for the next event** (no code at Nuki, or the event is near but has not started), **Active** during the event,
  **Suspended between events** (the code exists but is disabled). The sensor also exposes `keep_code`, `title_filter` and the window.
- **Authorization deleted outside the integration** (from the Nuki app): it is recreated **with the same code** at the next event (never between two events).
  If that code has meanwhile been taken by another authorization, or is refused by Nuki, a **new code** is generated and a warning is logged (without the code).
- **Vacation mode**: the profile is suspended like the others (unless it is in the "keep active" list). When the vacation ends, **the calendar decides**:
  a fixed code is never re-enabled outside its events.
- **Calendar unreachable**: a fixed code is neither disabled nor deleted "just in case"; the last known window is kept until it ends.
- **Limits**: a kept code counts toward the Keypad's 200 codes (software threshold 190). The calendar is read 60 days ahead; one event (current or next) at a time per profile.
  To **change** a fixed code (leak, a neighbour leaves), delete the profile and recreate it: it gets a new code.

![Calendar-driven profiles — fictitious data](docs/images/code-fixe-calendrier-light.png)
*Main card (fictitious data): a fixed-code profile "suspended between events", an active pet sitter, planned visitors, a fixed code waiting for its first event.*

## Existing accesses imported as profiles

Your codes, fingerprints, app accounts, remotes and NFC badges **already created at Nuki** (app or Nuki Web) show up as
"imported" profiles, with nothing to reconfigure:

- **Main card**: *Existing accesses (imported from Nuki)* section under the visitors, with the name (administrators;
  option *Show authorization names*, on by default), the type, the **fingerprints** of a Keypad code (count and names),
  the schedule, the state (active, disabled, scheduled, expired) and the last passage.
- **Sensors**: one *Existing access \<label\>* sensor per Keypad code, app account or NFC badge (remotes keep their
  *Remote* sensor); state = the access state, attributes = type, fingerprints, schedule, last passage, number of tracked
  passages, adopted profile type and person. **Never the code.**
- **History**: each use is attached to the access (Nuki log line carrying its `authId`, or `lastActiveDate` advancing)
  and visible in the *History* card by administrators.
- **Adopt** (administrators): *Adopt* button of an access, or the `adopt_authorization` service; it is associated with a
  **profile type** (family, cleaning, friends…) and/or a Home Assistant **person**. The adoption is only stored in Home
  Assistant: nothing is renamed, recreated or sent to Nuki. *Release* removes the adoption.
- **Safety**: an imported access is **never deleted by the rotation** (only codes prefixed `NA-` are, and every adopted
  access is excluded from each deletion plan). Enabling, disabling or deleting an existing access remains subject to the
  option *Allow … existing authorizations* (off by default) and to a confirmation.
- **Option**: *Show existing Nuki accesses as profiles* (on by default; card: `show_imported: false` to hide the section).

![Imported existing accesses — fictitious data](docs/images/profils-importes-light.png)
*"Existing accesses" section (fictitious data): codes with fingerprints, badge, remote, app accounts, adoption.*

![Adopt an existing access — fictitious data](docs/images/profils-importes-adopter.png)

## Cleaning between stays

For a **rental property**, *Options → Cleaning between stays & devices* links a profile (usually *Cleaning*,
`NA-MEN-…`) to the bookings:

| Setting | Effect |
|---|---|
| Enable | the profile no longer follows its weekly schedule: its code is valid **between two stays** |
| Delay after departure | slot start = departure time + delay (0 by default) |
| Latest end time | cuts the slot (same day, or the next day if that time has already passed) |
| Maximum duration | 12 h by default |
| No next stay | do nothing (default) or open a fixed-length slot (4 h by default) |

Same safeguards as the other profiles: 6-digit code kept, created a few days ahead, 190-code limit, deletion after the
slot. Slots appear **in green** in the calendar card (🧹), passages in the history card ("Cleaning between stays"). The
`nuki_accesxa_code_created` event carries `turnover: true`: the **Welcome message** blueprint, set to *Cleaning between
stays*, notifies the cleaner (code, address, slot).

## Door left open

For **each property** (rental *and* primary home), *Options → Door left open* tunes door monitoring. It reuses the door state already read from the lock
(*Nuki Door Sensor* or the Smart Lock Pro's built-in sensor): no extra Nuki call.

| Setting | Effect |
|---|---|
| Delay before the alert | defaults to the general *Door open* setting; the **Door left open** binary sensor turns on after it |
| Reminders (interval, maximum) | one reminder every N minutes up to the chosen maximum; 0 = no reminders |
| Snooze | length of **Snooze** (30 min by default) |
| Strong alert | shorter delay (never longer than the normal one), reminders twice as often, **critical** notification |
| Notifications | through the property's notification targets (or the general service); the text contains no code and no name |

The alert is **stronger** when **night mode** is on, when **everyone is away** (primary home), in **vacation mode**, or when a **rental is vacant** (no stay and
no cleaning in progress). **Acknowledge** stops the reminders until the door is closed; **Snooze** pauses them. The integration **never locks** the door by itself.
Entities: `binary_sensor` *Door left open*, `sensor` *Last door opening*, `button` *Acknowledge* and *Snooze*; event `nuki_accesxa_door_left_open` (`type`: `alert`,
`escalation`, `reminder`); action `acknowledge_door_open`. The **Door** section of the main and overview cards shows the state, duration, reasons and buttons. Blueprint: *Door left open*.

![Door left open — strong alert (demo data)](docs/images/porte-ouverte-light.png)

## Automatic cleaning code

For a **rental**, *Options → Cleaning code per stay* (off by default) creates, **after each departure**, a Keypad code named **`NA-MSJ-…`** for the cleaner. It is valid
from **departure + offset** (30 min by default) to **next arrival − margin** (60 min by default), capped at the maximum length (12 h by default, 1–48 h); with no next
stay it lasts the **default length** (4 h), then it is **deleted**.

- Safeguards: **190-code** soft limit per lock, at most **5 Nuki writes per hour** (the rest waits for the next cycle), no mass deletion, and cleaning codes of another
  property sharing the lock are never touched. Mutually exclusive with the *Cleaning between stays* profile (one per property).
- Synchronised in the **background** (like the other codes): startup never waits for it.
- Shown in the **access planning**, the calendar and the overview card (slot, *active / upcoming / skipped*). Entities: `binary_sensor` *Cleaning code active*,
  `sensor` *Next cleaning*. Actions: `skip_cleaner_code` (skip or restore a slot), `regenerate_cleaner_code` (new code). Event `nuki_accesxa_cleaner_code`
  (`created`, `deleted`, `skipped`, `restored`, `regenerated`), **never the code**. Blueprint: *Cleaning code*.

![Cleaning code in the calendar — demo data](docs/images/menage-code-light.png)

## Ready-made welcome message

For a **rental**, *Options → Welcome message* defines a **template** (French by default) with the placeholders `{prenom}`/`{first_name}`, `{logement}`/`{property}`,
`{arrivee_date}`, `{arrivee_heure}`, `{depart_date}`, `{depart_heure}`, `{nuits}`, `{adresse}`, `{instructions}`, `{wifi}` and `{code}`. Replacement is **safe** (no Jinja).
The **Prepare the welcome message** button and the `render_welcome_message` action render the text for a stay (the next one by default): a service response for
automations, a persistent notification for the administrator.

- The **code** is included only if an **administrator** explicitly asks (`include_code`) **and** the code-display option is on. The persistent notification, visible to every
  Home Assistant user, **never** contains the code (`[code not included]`).
- The rendered message is **never stored, logged or put in an attribute**; Wi-Fi and instructions are masked in diagnostics.
- **Nothing is sent to the guest** automatically: you copy or forward the message yourself.

![Ready-made welcome message — demo data](docs/images/message-accueil-light.png)

## Nuki Opener

An Opener (type 2) appears like the locks, labelled "(Opener)" in the configuration.

- **Ring to Open** and **Continuous mode** `binary_sensor`s; detailed state (`online`, `ring_to_open_active`, `open`…). The
  Opener is powered by the intercom: **no battery** (empty sensor).
- Log: **doorbell** (action 224) with *ring suppression* (`openerLog.flagDoorbellSuppression`) and the source;
  `nuki_accesxa_ring` event (after the first cycle), local history, *Doorbell* blueprint.
- Actions **disabled by default** (option *Allow Opener actions*): Ring to Open and Continuous mode switches, *Open
  (electric strike)* button, `opener_action` service, buttons in the card (administrators). The `lock` entity and the
  `lock_action` service refuse an Opener (action codes do not mean the same thing).
- Keypad codes (type 13): a Keypad paired with the Opener receives the profile codes like a lock; a guest opening with
  the Keypad counts as **actual arrival**.

## Real time (Nuki webhooks)

**What is possible.** Nuki offers *decentral webhooks* (`/api/decentralWebhook`): on every state change, new log entry,
authorization or configuration change, Nuki sends a signed POST (`X-Nuki-Signature-SHA256`, HMAC-SHA256 of the body with
the secret received at registration).

**What is not possible with a plain token.** Registration requires the OAuth scope `webhook.decentral`, reserved for
**Nuki Advanced API** integrations validated by Nuki (OAuth2 *code* flow). An API token created in Nuki Web does not have
it: Nuki answers **401**. In that case the integration shows *Not authorized (Advanced API required)*, opens a repair and
**carries on by polling** — nothing else changes.

When the option is enabled (*Options → General settings*, off by default):

1. a Home Assistant webhook is created (random id, POST only);
2. its public address is a **Nabu Casa cloudhook** if a subscription is active, otherwise Home Assistant's **external
   HTTPS** URL;
3. the integration tries to register it at Nuki (`DEVICE_STATUS`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`);
4. every message is **verified** before any processing (otherwise 401): a `DEVICE_STATUS` updates the state without an
   API call, the others trigger a targeted re-read;
5. as long as messages arrive (or less than 26 h after registration), background polling goes to 30 min; it is
   **never removed** (Nuki only relays changes made in the app at the daily synchronization).

*Manual mode*: if you registered the webhook yourself (OAuth tool of an Advanced API integration), paste the secret in the
options: the integration simply receives and verifies. The webhook is removed when the option is turned off or the
integration deleted. The **Nuki webhooks** diagnostic sensor shows the state, the last message, the received/rejected
counts — never the URL or the secret.

## Family and map

A **Family** profile applies to `person` entities: **each member has their own code**, assigned and displayed **locally**.
If you enable the notification, the member gets a message on their phone (`notify.mobile_app_*`) at every passage.

The **map** (Leaflet + OpenStreetMap, bundled with the integration, no CDN, loaded on demand) shows the properties and the
position of linked members. Offline, the coordinates list and the links remain available.
The map section of the main card is collapsible; the dedicated card has its own visual editor.

## Lovelace cards

The cards are registered automatically (files served under `/nuki_accesxa_static/…`), with no manual resource to add.

```yaml
# Main card: lock, stay, visitors, collapsible map, log
type: custom:nuki-accesxa-card
property: ma_maison          # optional: property id
show_map: true
show_profiles: true
activity_count: 5
```

```yaml
# Calendar: stays as bands (rental) or Access plan (primary home)
type: custom:nuki-accesxa-calendar-card
mode: auto                    # auto | stays | plan
property: ma_maison           # primary home: which one to show (optional)
entities:
  - calendar.reservations_exemple   # rental: the property's calendar entity
show_profiles: true
show_occupancy: true
```

```yaml
# Map: properties and family
type: custom:nuki-accesxa-map-card
properties: [ma_maison]       # empty = all
show_persons: true
show_links: true
zoom: 15
height: 280
```

```yaml
# Passage history of a profile (or of all)
type: custom:nuki-accesxa-history-card
property: ma_maison          # optional
profile: all                 # or a profile id
limit: 50
```

## Overview and Status page

```yaml
# All properties at a glance + Status tab
type: custom:nuki-accesxa-overview-card
view: homes        # or status
days: 14           # 7- or 14-day timeline
show_locks: true
accent: "#03a9f4"  # optional
```

The **Properties** tab summarises each property: occupied or vacant, next arrival and departure, cleaning slots, a **7- or
14-day timeline** (stays, arrivals, departures, cleaning), lock and door state, battery and the Keypad code count against the
limit. No code and no guest name. The **Status** tab shows the last synchronisation and its cadence, Nuki API usage (per
minute and per hour, 429 refusals), codes against the limit (180 warning, 190 soft block, 200 Nuki limit), webhook state,
rotations in progress, errors and pending repairs, with a **Synchronise now** button (administrators: it only calls the
`refresh` action). Visual editor, French / English, light and dark themes.

![Overview — demo data](docs/images/vue-ensemble-light.png)

![Status page — demo data](docs/images/statut-light.png)

## See (and manage) all the lock's authorizations

By default the integration only **touches** the `NA-…` codes it creates, but it **displays** everything the Nuki Web API
exposes for the lock:

| Category | API source | Visible details |
|---|---|---|
| App accounts (type 0) | `GET /smartlock/{id}/auth` | name, active or not, remote access, number of uses, last use, days and times |
| Keypad codes (type 13) | same | name, active, dates and times, last use; **the code itself is never displayed** |
| Keypad 2 fingerprints | `fingerprints` property of a Keypad code | count and names (local); see the FAQ |
| Fob remotes (type 2) | same | name, active, last use, Fob actions; **no battery** in the API; pairing **on the lock** only |
| NFC badges (type 5) | same | name, active, last use |
| Nuki Web account users | `GET /account/user` | name (local), **masked** e-mail, number of linked accesses |

The **Authorizations tab** of the main card (visible to administrators) offers filters (category, origin *Nuki Accès XA*
or *Existing*, state, search by name). Codes managed by the integration (guests, profiles) are marked *Nuki Accès XA* and
have no manual action. For existing authorizations, the *disable / enable / delete* actions only appear if you turn on,
in *Options → General settings*, **"Allow enabling, disabling and deleting existing authorizations"**. Each action then
asks for a confirmation (dialog), applies to **a single** authorization (never in bulk), goes through `confirm_unmanaged`
and is limited to 5 changes per hour for the switches. Disabling erases nothing; deleting is permanent.

### Reveal a code on demand (eye button)

Codes stay **masked (••••••) by default**. An **administrator** can click the eye next to a code (current stay, imported
existing access, Authorizations tab): the `reveal_code` action reads the code **at Nuki at that moment**, the card shows it
for **30 seconds** with a **Copy** button, then masks it again. The action refuses any non-administrator user (and any call
without a user, such as an automation: the code would stay in traces). The code is **never** put in a state, an attribute,
an event, a log or the diagnostics (tested). The option *Allow code display (administrators)* (*Options → General
settings*) is **on by default**; when off, the eye is hidden and requests are refused.

![Code revealed for 30 s — demo data](docs/images/profils-importes-code.png)

The names of existing accounts, fingerprints and codes stay **in Home Assistant** (option *Show authorization names*);
they are never sent anywhere else, are absent from the diagnostics, and the activity log attributes them to the
authorization concerned (`actor_name`, empty for a non-administrator).

## Entities

| Entity | Where | Role |
|---|---|---|
| `calendar` Reservations | **rental** property | stays (and profile slots) |
| `sensor` Occupancy, Next arrival, Actual arrival, Current stay | **rental** property | rental state |
| `sensor` Stay state | **rental** property | `no_reservation`, `awaiting_checkin`, `checked_in`, `checked_out`; `source` attribute (`automatic`, `door_code`, `early_checkout`), no name or email |
| `calendar` Access plan | **primary home** | recurring slots of the attached profiles (never stays) |
| `sensor` Family presence; `binary_sensor` Someone home, one presence per member | **primary home** | number and list of people at home (`person` entities) |
| `sensor` Last opened by, Last opened at | **primary home** | profile or person (never a code) and time of the last passage |
| `binary_sensor` Occupied | property | depending on the *occupancy mode* option: after the **actual arrival** (default) or during the calendar window |
| `sensor` Access *\<profile\>* | profile | `active`, `pending`, `scheduled`, `suspended`, `expired` |
| `switch` *\<profile\>* | profile | enable / suspend |
| `switch` Auto-lock when everyone is away; `switch` Vacation mode | **primary home** | one pair per home (see *Primary home features*) |
| `binary_sensor` *\<child\>* home today; `sensor` *\<child\>* last return; `sensor` Temporary codes | **primary home** | children's return and number of active temporary codes (never a code) |
| `sensor` Keypad codes | property / lock | number of codes used (limit 200, or 100 on Smart Lock 1.0 / 2.0 and Opener) |
| `sensor` Authorizations (total); App accounts, Keypad codes (all), Fingerprints, Remotes, NFC badges | lock | count per category; the `items` attribute lists each authorization (type, origin, state, last use, schedule, fingerprint count) — **never the code** |
| `sensor` Existing access *\<label\>* | lock | **imported profile**: a Keypad code (with fingerprints), an app account or an NFC badge already at Nuki; state `active`, `disabled`, `scheduled`, `expired`; attributes: fingerprints, schedule, last passage, adopted profile type / person — **never the code** |
| `sensor` Remote *\<label\>* | lock | last use of a Fob; attributes: enabled, number of openings, linked profile (local link) |
| `sensor` Summary (Assist) | lock | short sentence ("Lock locked, door closed, battery 82 %…"), in French or English depending on Home Assistant's language |
| `switch` *\<existing authorization\>* | lock | **only if** the option *Allow … existing authorizations* is on (off by default): enable / disable an app account, a remote or a manual code |
| `sensor` Lock state, Detailed door state (diagnostic), Door open since, Battery, Mode, Nuki Web connection, Last activity | lock | current state |
| `binary_sensor` Online, Battery critical, Keypad battery critical, Door sensor battery critical, Charging, Door, Door open while locked | lock | alerts |
| `sensor` Firmware, Hardware, Configuration, Authorizations, Nuki Web account | lock / account | diagnostics |
| `lock` Lock | lock | **optional** (option *lock entity*, off by default), requires `smartlock.action`; never for an Opener |
| `binary_sensor` Ring to Open, Continuous mode | Opener | Opener state |
| `switch` Ring to Open, Continuous mode; `button` Open (electric strike) | Opener | **only if** the option *Opener actions* is on |
| `binary_sensor` Door left open; `sensor` Last door opening; `button` Acknowledge / Snooze | property (**both types**) | door monitoring (see *Door left open*) |
| `binary_sensor` Cleaning code active; `sensor` Next cleaning; `button` Prepare the welcome message | **rental** property | automatic cleaning code and welcome message (options off by default) |
| `sensor` Nuki webhooks | account | diagnostic: `disabled`, `not_authorized`, `no_url`, `registered`, `active`, `manual`, `error`; last message, counters |
| `switch` Night mode | **primary home** | enables night security (off by default); attributes: window, open-door threshold, last result |
| `sensor` Weekly report ; `sensor` Entries (7 days) | **primary home** | date of the last report (`report` attribute: counters and profile labels); number of identified entries |
| `sensor` Battery days left (estimated) ; Battery replacement (estimated) | lock (diagnostic) | regression estimate; unknown while the history is too short |

## Events

| Event | When | Main content |
|---|---|---|
| `nuki_accesxa_arrival` | start of a stay | property, dates, nights, `location` |
| `nuki_accesxa_departure` | end of a stay | same; after an early checkout: `early_checkout: true` and `checked_out` |
| `nuki_accesxa_guest_arrived` | first opening with a stay's code | `arrived`, dates, `location` |
| `nuki_accesxa_profile_access` | passage of a profile | type, label, member, time, action, `location` |
| `nuki_accesxa_code_created` | code created at Nuki | type, validity, `location`, `turnover` (cleaning between stays) |
| `nuki_accesxa_activity` | Nuki log entry | type, action, date, properties concerned |
| `nuki_accesxa_invalid_code` | refused Keypad attempt (code, fingerprint or badge) | count in the window, methods, timestamps; **never the entered code** |
| `nuki_accesxa_unmanaged_auth_created` | new authorization outside the integration | type, category; the name only if the display option is on |
| `nuki_accesxa_door_left_open` | door open longer than the threshold | duration, threshold, lock; once per opening period |
| `nuki_accesxa_door_locked_open` | door open while the lock is locked | door and lock state |
| `nuki_accesxa_fob_used` | remote used | id, last use, linked profile; the name only if the display option is on |
| `nuki_accesxa_ring` | doorbell detected by an Opener | device, time, `suppressed` (ring muted), properties |
| `nuki_accesxa_family_presence` | a member arrives / leaves (primary home) | property, person, `arrived` / `left`, `someone_home`; no code, no Nuki name |
| `nuki_accesxa_child_home` / `nuki_accesxa_child_late` | a child came home / not home yet (primary home) | home, person, `method`, `late` or `expected`; no code, no Nuki name |
| `nuki_accesxa_auto_lock` | automatic locking (primary home) | `result`: `locked`, `failed`, `door_open` or `visitor` |
| `nuki_accesxa_temp_code` | temporary code (primary home) | `type`: `created`, `used`, `used_deleted`, `expired`, `deleted`; local key, never the code |
| `nuki_accesxa_vacation` | vacation mode (primary home) | `type`: `started` or `ended` |
| `nuki_accesxa_household_alert` | missed visit or out-of-slot passage (primary home) | `type`, property, profile, slot; no code, no Nuki name |
| `nuki_accesxa_night` | night security (primary home) | `type`: `entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`; profile label, time, `photo` (boolean); no code, no name |
| `nuki_accesxa_cleaner_code` | automatic cleaning code (rental) | `type`: `created`, `deleted`, `skipped`, `restored`, `regenerated`; stay key, never the code |
| `nuki_accesxa_weekly_report` | weekly report sent | property, `report` (counters and profile labels) |
| `nuki_accesxa_battery_forecast` | early battery reminder | lock (last 4 digits), `pct`, `days`, `date` |

`location` contains `address`, `latitude`, `longitude` and `links` (`google_maps`, `waze`, `apple_maps`). Events **never**
contain the code.

## Services

| Service | Role |
|---|---|
| `refresh` / `sync_lock` | restart the synchronization |
| `cleanup_orphans` | delete orphan guest codes |
| `get_code` / `regenerate_code` | read / regenerate a stay's code (administrator) |
| `early_checkout` | early checkout: ends the current stay's code now, marks the stay checked out (departure event), never recreated afterwards; also a card button (administrator) |
| `reveal_code` | read a Keypad authorization's code on demand (administrator user, option on) |
| `get_access_info` | code, address and links for a welcome message (administrator) |
| `create_profile` / `update_profile` / `delete_profile` | manage profiles (`calendar_entity`, `keep_code`, `title_filter` for a calendar-driven code) |
| `set_profile_enabled` | enable or suspend a profile |
| `list_profiles` / `get_profile_history` | local read |
| `create_temporary_code` / `delete_temporary_code` | `NA-TMP-…` temporary code (duration, label, single use); the code is only returned to an administrator (primary home) |
| `retry_temporary_code` | recreate a temporary code that is missing on Nuki (same label, remaining duration, new code); administrator |
| `acknowledge_door_open` | acknowledge or snooze the door-left-open reminders |
| `skip_cleaner_code` / `regenerate_cleaner_code` | skip or restore a cleaning slot / regenerate its code (rental) |
| `render_welcome_message` | render a stay's welcome message (service response; code only for an administrator who asks) |
| `set_vacation_mode` | start / end vacation mode, with dates, keep list and `dry_run` (primary home, administrator) |
| `mark_child_home` | declare a child's return by hand (primary home, administrator) |
| `extend_profile_access` | extend a profile's end date by N days (primary home, administrator) |
| `adopt_authorization` | attach (or release) an existing Nuki access to a profile type / an HA person, **locally only** |
| `link_fob` | link (or unlink) a remote to a profile, **locally only** |
| `lock_action` | lock / unlock / open (**explicit**, `smartlock.action`); refused for an Opener |
| `opener_action` | Opener: `activate_rto`, `deactivate_rto`, `electric_strike`, `activate_cm`, `deactivate_cm` (option *Opener actions*) |
| `get_activity_log` / `list_authorizations` | Nuki reads |
| `create_keypad_code` / `update_authorization` / `delete_authorization` | direct authorization management |
| `set_lock_config` | lock settings |
| `send_weekly_report` | send the weekly report now and return it as the response (primary home, administrator) |
| `delete_entry_photos` | erase all entry photos (one home or all) |

Services that read or write a code are **reserved for administrators**.

## Blueprints

Fifteen automation blueprints are provided in [`blueprints/automation/nuki_accesxa/`](blueprints/automation/nuki_accesxa)
(HACS does not install blueprints: import them by their address). Each name carries a tag: **🏠 Primary home**, **🧳 Rental** or **🔑 All types**. Names, descriptions and inputs are bilingual, and each
one has a *Message language* input (French by default).

Each blueprint also exists **in German, Italian and Dutch**, in separate files: [`de/`](blueprints/automation/nuki_accesxa/de), [`it/`](blueprints/automation/nuki_accesxa/it) and [`nl/`](blueprints/automation/nuki_accesxa/nl) (same file name, same logic). Name, description, inputs, option labels and notification texts are in the language of the folder; the *Message language* input there offers the five languages and defaults to the folder's language. The import buttons below point to the bilingual version.

| Blueprint | Role | Import |
|---|---|---|
| Low battery | notifies when the lock or Keypad battery is critical, then reminds every N days | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Flow_battery.yaml) |
| Welcome message | builds the message (code, address, Google Maps / Waze / Apple Maps links) when the code is created, at arrival or **between two stays for the cleaner**, and hands it to **your** send action | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fwelcome_message.yaml) |
| Cleaning code per stay | notifies you when a stay's cleaning code is created, updated, deleted, skipped or regenerated (**without the code**) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fcleaner_code.yaml) |
| Access end reminder | notifies N days before the end date of an access profile | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fprofile_expiry_reminder.yaml) |
| Family member arrives or leaves | notification when a person arrives or leaves, and when nobody is home any more | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Ffamily_presence.yaml) |
| Children coming home | notification when a child comes home and a "not home yet" alert (one child or all) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fchild_return.yaml) |
| Automatic lock on leaving | notifies when the door was locked, could not be, was left open, or a visitor is estimated inside | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fauto_lock.yaml) |
| Missed visit or out-of-slot passage | notifies when a doctor, nurse, cleaner or caretaker did not come, or an access is used outside its slot | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fhousehold_alert.yaml) |
| Refused Keypad attempts | alerts after N refused codes, fingerprints or badges within a window (adjustable threshold and duration) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Finvalid_code.yaml) |
| New authorization outside the integration | notifies when an account, a code or a badge is created from the Nuki app | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Funmanaged_auth.yaml) |
| Door left open | notifies when the door stays open longer than the threshold (5 min by default, adjustable) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fdoor_left_open.yaml) |
| Door open while locked | notifies of an unusual state (forced door or sensor to recalibrate) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fdoor_locked_open.yaml) |
| Remote used | triggers a scene, an arrival or a notification when a Fob is used | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Ffob_used.yaml) |
| Doorbell (Opener) | notification, chime or camera when the intercom rings (option: only if the ring is muted; option: **Create a 2 h code** button on the notification, primary home) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fring.yaml) |
| Night security | reacts to `nuki_accesxa_night`: light, siren, camera or message at the start of the night, on every entry and when the door stays open | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnight_security.yaml) |

## Automation examples

All the values below (address, coordinates, identifiers) are **fictitious**.

### Welcome message at the start of the stay

```yaml
automation:
  - alias: "Guest welcome message"
    triggers:
      - trigger: event
        event_type: nuki_accesxa_arrival
    actions:
      - action: nuki_accesxa.get_access_info
        data:
          property_id: "{{ trigger.event.data.property_id }}"
          reservation_key: "{{ trigger.event.data.reservation_key }}"
        response_variable: access
      - action: notify.notify
        data:
          message: >-
            Welcome! Address: {{ access.location.address }}.
            Keypad code: {{ access.code }}.
            Directions: {{ access.location.links.google_maps }}
            (Waze: {{ access.location.links.waze }}).
```

### A family member has arrived

```yaml
automation:
  - alias: "Family member came in"
    triggers:
      - trigger: event
        event_type: nuki_accesxa_profile_access
        event_data:
          kind: family
    actions:
      - action: notify.mobile_app_exemple
        data:
          message: "{{ trigger.event.data.member_name }} came in at {{ now().strftime('%H:%M') }}."
```

### Test address (demonstration data)

```yaml
# Example location entered in a property's configuration — fictitious values
address: "12 rue de l'Exemple, 00000 Ville-Exemple"
location:
  latitude: 48.0000
  longitude: 2.0000
```

## Screenshots

*Demonstration data, no real information.*

![Cards — light theme](docs/images/cards-light.png)

![Authorizations tab — fictitious data](docs/images/autorisations-light.png)
*Authorizations tab (fictitious demonstration data): accounts, codes, fingerprints, remotes, NFC badges, origin and state.*

![Cards — dark theme](docs/images/cards-dark.png)

![Property map](docs/images/map-card.png)

![Access history — fictitious data](docs/images/historique-light.png)
*Passage history card (fictitious demonstration data): date, visitor, method (code, fingerprint, remote or door).*

![Door sensor — fictitious data](docs/images/porte-light.png)
*Main card (fictitious demonstration data): door open for 8 min, "open and locked" alert.*

![Nuki Opener — fictitious data](docs/images/opener-light.png)
*Main card of an Opener (fictitious data): Ring to Open active, continuous mode, last doorbell (muted), action buttons
(option enabled), "Real time" webhook badge.*

![Photos, night, report, battery — fictitious data](docs/images/veille-photos-nuit-bilan-light.png)
*Main card (fictitious data): night mode, photo on every entry, latest entries with thumbnails, weekly report and predictive battery.*

![History with photos — fictitious data](docs/images/historique-photos-light.png)
*History card (fictitious data): a thumbnail for every photographed entry (administrators).*

![Watch — dark theme, fictitious data](docs/images/veille-photos-nuit-bilan-dark.png)
*Same card in the dark theme (fictitious data).*

![Cleaning between stays — fictitious data](docs/images/menage-calendrier-light.png)
*Calendar card (fictitious data): stays as bands and cleaning slots between two stays in green.*

## FAQ

**My lock is not attached to any home: does it show up?** Yes. Every smart lock or Opener on your Nuki account is created automatically (device, state, battery, sensors, lock/Opener entity depending on your options) at the next refresh; you can attach it to a home later in the options, with no duplicates. Authorization entities only exist for an attached lock.

**Do I need a Bridge?** Not for a Smart Lock Pro (built-in Wi-Fi). You need one for an older model without Wi-Fi.

**Are my existing codes touched?** No. Only Keypad-type codes whose name starts with `NA-` (configurable prefix) are
managed; the others are **displayed** (*Authorizations* tab) but never modified or deleted, unless you enable the
existing-authorizations management option and confirm each action.

**I do not see my app accounts and fingerprints.** They appear in the card's *Authorizations* tab and in the *App
accounts*, *Keypad codes (all)*, *Fingerprints*, *Remotes* and *NFC badges* sensors. If the list is empty, check that the
token has the `smartlock.auth` scope; for the account users, the `account` scope (otherwise the user list stays empty,
without an error).

**What does the API show for fingerprints?** Only the `fingerprints` property of a *Keypad code* (13) authorization: an
object `{fingerprint id: name}`. There is **no "fingerprint" resource** in the Nuki Web API: no separate list, no last-use
date or per-fingerprint activation, no adding or deleting a single fingerprint (do it in the Nuki app). For each Keypad
code the integration therefore shows the **number** of fingerprints (✋ icon) and their (local) names; disabling the code
also disables its fingerprints. In the activity log, an opening by fingerprint is recognized thanks to the `source` field (2).

**Why does an app account have no code?** Only Keypad codes (type 13) carry a `code`; it is never displayed here anyway.

**Pet sitter, neighbours, strangers: how do I set this up?** Create a Home Assistant calendar (for example a *Local Calendar* named "House access") and add one
event per visit with a simple title. Then, in *Options → Add an access profile*, create one profile per case, all on that calendar:
- **Pet sitter** (type *Caretaker*): filter "pets", *Keep the same code* unchecked. Each holiday ("Pets care") gets a **new code**, created 2 days ahead and deleted afterwards.
- **Neighbours** (type *Friends*): filter "neighbours", **Keep the same code between events** checked. They **always keep the same code**, which only works during the
  "Neighbours" events (disabled at Nuki the rest of the time).
- **Strangers** (type *Custom*): filter "visit", unchecked: a **new code for every event**. For a same-day visit, the `create_temporary_code` action is enough (5 minutes to 24 hours).
During a vacation, vacation mode can suspend the other accesses while keeping these (the "keep active" list). A **Keypad without NFC** works too: the integration only creates
Keypad codes (type 13), available on the Keypad, Keypad 2 and Keypad 2 NFC; only fingerprints are reserved to the Keypad 2.

**How many codes?** On a Smart Lock 3.0, 4th or 5th generation, the Keypad accepts 200 codes; the integration stops at **190**
to keep a margin (warning at 180). On a Smart Lock 1.0 / 2.0 and on the Opener, Nuki's limit is **100** codes: stop at **95**,
warning at 90. The limit is picked lock by lock from the device type reported by Nuki
([source: Nuki help, “Maximum number of users” table](https://help.nuki.io/hc/en-001/articles/5543038254353)).

**What if Airbnb or Booking returns an empty calendar?** A guest code is only deleted once its reservation has been missing for
**3 successful syncs in a row** (adjustable from 1 to 10 in *Configure → Settings*). A stay **in progress or starting within
24 h** is never deleted for that reason alone: a “Reservation missing from the calendar during a stay” repair appears and the code expires on its own
at the planned date. If Nuki accepts a deletion without applying it, the integration checks on the next cycle, retries with a
growing delay (15 min, 30 min… up to 24 h) and opens a repair after 3 failures.

**Why does the code not appear right away?** The Nuki API is asynchronous: a created code becomes visible about 15 to 20 s
later. The integration waits and avoids duplicates.

**Is a visitor's name sent to Nuki?** No. Nuki only sees `NA-MEN-1a2b3c4d`. Labels and people stay in Home Assistant.

**Can I open my door from Home Assistant?** Only if you enable the `lock` entity (or the `lock_action` service) with a
token that has the `smartlock.action` scope. It is disabled by default.

**Where do I read a PIN?** The cards' eye button (30 s, copyable), or `reveal_code` / `get_code` / `get_access_info`, reserved for administrators (option *Allow code display*).

**How do I get warned about a series of refused codes?** The `nuki_accesxa_invalid_code` event is fired on every refusal
(code, fingerprint or badge, **never the entered code**). A repair and a notification appear when the threshold is crossed
(3 refusals in 10 min by default, adjustable in the options). Also import the *Refused Keypad attempts* blueprint.

**What happens if someone creates an access in the Nuki app?** On the next cycle, the `nuki_accesxa_unmanaged_auth_created`
event is fired, a persistent notification and a repair appear, and the *New authorization outside the integration*
blueprint can notify you. The integration does not touch it. The first cycle after installation (or after adding a lock)
emits nothing: it only records the identifiers already present.

**Is the door sensor supported?** Yes, as soon as it is paired (*Nuki Door Sensor* accessory or the sensor built into the
Smart Lock Pro 5: the API does not tell them apart). You get a door `binary_sensor`, a detailed state sensor, the time the
opening started, a "door open for X min" alert (threshold in the options, 5 min by default) and a "door open while locked"
alert. Auto-lock settings are done with the existing `set_lock_config` service. The Web API cannot enable the sensor, set
its sensitivity or the "door left open" delay. On an installation already in place, the door sensor was disabled by
default: re-enable it in the entity registry if needed.

**Can I pair a remote (Fob) from Home Assistant?** No: pairing is done on the lock, in the Nuki app. Once paired, the remote
appears in the *Authorizations* tab (remote icon), with a last-use sensor. The API does **not** expose its battery. A press
is mostly detected through `lastActiveDate` advancing; the Nuki log often carries a *button* without an id, which does not
allow telling it apart from the lock body's button. The `link_fob` service associates a remote with a profile (family,
etc.) only in Home Assistant. The *Remote used* blueprint can start a scene or an arrival.

**Does the integration work offline?** No: it depends on the Nuki Web API (`connectivity: cloud`).

## Troubleshooting

| Symptom | Likely cause | Solution |
|---|---|---|
| "Token refused" / authentication repair | expired or revoked token | *Reconfigure* or restart authentication with a new token |
| Error 403 | missing scope | add `smartlock.auth`, `smartlock.log` (and `smartlock.action` if needed) |
| Error 429 | too many requests (≈ 100/min) | the integration slows down by itself; increase the intervals |
| Error 402 / 426 | feature not included in the Nuki Web plan | upgrade the account |
| Code missing from the Keypad | synchronization has not run yet | wait 20 s, or use the `sync_lock` service |
| No actual arrival | log not read yet, or opening without a code | check the `smartlock.log` scope; the event comes from the first opening with the stay's code |
| Empty map | no network to OpenStreetMap (tiles) | the coordinates list and the links remain displayed |
| "Code limit almost reached" repair | 180 codes or more on the lock (new codes blocked at 190) | delete unused codes in the *Authorizations* tab or the Nuki app |
| "Calendar unreachable" repair | unreadable calendar or iCal feed (codes left intact) | **Fix** button of the repair: pick another calendar or iCal URL |
| "Unavailable" entities of a former property | property or lock removed from the configuration | reload the integration: they are removed from the registry automatically |

For a bug report, attach the integration's **diagnostics** (token, address, names and PINs are masked).

## Uninstalling

Delete the integration in *Devices & services*, then the folder or the HACS repository. The `NA-…` codes still present on
the lock are not deleted automatically: use `cleanup_orphans` **before** removing the integration, or delete them in the
Nuki app.

## Known limitations

- Nuki webhooks: only with a **Nuki Advanced API** integration (scope `webhook.decentral`); otherwise periodic polling.
  Changes made in the Nuki app only arrive at the daily synchronization.
- Opener: `openerAdvancedConfig` is not written (ring suppression, durations); set them in the Nuki app.
- A Keypad code is not updated instantly (asynchronous API, ≈ 16 s).
- The map uses one third-party service on the browser side: OpenStreetMap tiles. The Leaflet library is bundled with the integration (no CDN).
- No code creation for locks without a Keypad; days/times are those of the Nuki API.
- Calendar-driven profiles follow the current or the next event (60 days ahead). Without *Keep the same code*, the code is deleted between events.
- Watch: the **Keypad has no percentage** in the Nuki API (critical flag only, no estimate); the **Frigate clip** is not supported (snapshot, otherwise camera); the night lock only happens with the **door closed** and never unlocks; the "door open too long" alert needs a door sensor; photos are **optional** and private; rental guest stays are not recorded.

## Verification status

- Passing: 353 pure Python tests (`pytest`: modules, API client against a fake server, bilingual translations, cards
  and blueprints), 124 tests with a **real Home Assistant** (`tests_ha`, simulated Nuki server and calendar: flows,
  reauthentication, notifications and events, WebSocket, code reveal), `pyflakes`,
  `node --check` on the cards, JSON/YAML validity, privacy check.
- Measured line coverage: 98%, every module above 95% (Silver target: **reached**, self-assessment); strict `mypy`: 0 errors. `hassfest` and HACS validation run in CI.
- Automated tests exercise real actions on the lock (lock, unlock, create a code) **only in simulation**. The integration is nevertheless used on a real Smart Lock Pro.
- The quality scale (`quality_scale.yaml`) is a **self-assessment**, not a certification.

## Privacy and security

The token is never logged nor exposed; it is only stored in the config entry. Codes are kept in Home Assistant's storage
(held before the API call to recover after a stop), visible only to an administrator (on demand, via the eye button / `reveal_code`: never in states, attributes, events,
logs or diagnostics). Diagnostics mask the token,
addresses, coordinates, labels and people. See [SECURITY.md](SECURITY.md).

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
pytest -q
pyflakes custom_components tests

# Full Home Assistant test bench (setup wizard, startup, repairs):
pip install -r requirements_test_ha.txt
python -m pytest tests_ha -q
```

Documentation: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (French) · [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) ([FR](docs/API_COVERAGE.md)) ·
[docs/RESEARCH.md](docs/RESEARCH.md) (French) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md).

## In the press

A big thank you to the sites that featured Nuki Accès XA on 9 December 2026! 🙏

- 🇩🇪 **SmarthomeAssistent** — [Nuki Accès XA | Keypad-Codes in Home Assistant automatisch](https://www.smarthomeassistent.de/nuki-acces-xa-home-assistant-keypad-codes/) (9 December 2026)
- 🇩🇪 **simon42** — [Nuki Keypad: Gästecodes in Home Assistant automatisch](https://www.simon42.com/nuki-keypad-codes-home-assistant-automatisch/) (9 December 2026)
- 🇮🇹 **SmartDomotica** — [Home Assistant, arriva Nuki Accès XA: codici Keypad automatici per gli ospiti](https://www.smartdomotica.it/news/nuki-acces-xa-codici-keypad-automatici-ospiti) (9 December 2026)
- 🇳🇱 **Slimme Woning** — [Nuki-keypad maakt voortaan zelf gastcodes voor gasten van je vakantiewoning](https://slimme-woning.nl/nuki-keypad-gastcodes/) (9 December 2026)
- 🇳🇱 **Tink** — [Nuki keypad gastcodes automatisch aanmaken](https://www.tink.nl/blog/nuki-keypad-gastcodes-home-assistant/) (9 December 2026)

## Licence

[MIT](LICENSE) © Xavier Descamps (XAV59213). Product images © Nuki Home Solutions. Bundled third-party library: [Leaflet 1.9.4](https://leafletjs.com) © Volodymyr Agafonkin, BSD 2-Clause licence ([custom_components/nuki_accesxa/frontend/leaflet/LICENSE](custom_components/nuki_accesxa/frontend/leaflet/LICENSE)).
