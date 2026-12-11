"""Textes des notifications envoyées par l'intégration (français / anglais / allemand / italien / néerlandais), module pur.

La langue suit celle de Home Assistant (``hass.config.language``) ; tout ce qui n'est ni français, ni allemand, ni italien, ni néerlandais
retombe sur l'anglais (l'allemand, l'italien et le néerlandais sont dans ``messages_extra.py``). Les noms de logement, de profil et de personne sont insérés tels quels (données locales).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from .messages_extra import DE as _DE, IT as _IT, NL as _NL

PRODUCT = "Nuki Accès XA"

MESSAGES: dict[str, dict[str, str]] = {
    "fr": {
        "real_arrival": "Arrivée réelle détectée au logement {name}.",
        "code_created": "Code Keypad créé pour {name} (séjour du {date}).",
        "profile_pass": "{who} : passage à {time} ({name}).",
        "profile_pass_member": "Accès {name} : passage enregistré à {time}.",
        "family_arrived": "{who} est arrivé(e) à {name}.",
        "family_left": "{who} est parti(e) de {name}.",
        "family_empty": "Plus personne à la maison ({name}).",
        "out_of_hours": "{who} : passage à {time} hors du créneau prévu ({name}).",
        "missed_visit": "Visite non constatée : {who} était attendu(e) de {start} à {end} ({name}).",
        "who_existing": "Accès existant",
        "type_effects_primary": (
            "Les entités de séjours (Arrivée réelle, Prochaine arrivée, Réservations, Séjour en cours, Occupation et Occupé) "
            "seront retirées ; vous obtiendrez la présence de la famille, la dernière ouverture et la vue des visiteurs. "
            "Le calendrier et l'URL iCal sont conservés (inutilisés) pour pouvoir revenir en arrière. "
            "{guests} Les profils d'accès et les accès existants ne changent pas."),
        "type_effects_rental": (
            "Les entités de présence de la famille seront retirées ; vous obtiendrez les séjours, l'occupation voyageur et "
            "les codes par réservation. Ajoutez ensuite un calendrier ou une URL iCal (Options → Rattacher un calendrier). "
            "Les profils d'accès et les accès existants ne changent pas."),
        "type_rental": "Location (séjours de voyageurs)",
        "type_primary": "Maison principale (famille et visiteurs)",
        "type_guests": "{count} code(s) de séjour géré(s) seront supprimés au prochain cycle.",
        "type_no_guests": "Aucun code de séjour géré n'est en cours.",
        "door_left_open": "Porte ouverte depuis {minutes} min sur la serrure …{lock}.",
        "door_locked_open": "Porte ouverte alors que la serrure …{lock} est verrouillée.",
        "arrival": "Arrivée au logement {name}.",
        "departure": "Départ du logement {name}.",
        "unmanaged": "Nouvelle autorisation ({category}) détectée sur la serrure …{lock}, créée hors de Nuki Accès XA.",
        "unmanaged_persistent": "Nouvelle autorisation ({category}) sur la serrure …{lock}, créée hors de Nuki Accès XA.",
        "invalid_attempts": "{count} tentatives d'accès refusées sur la serrure …{lock} en {minutes} min.",
        "stay": "Séjour",
        "preview_item": "• {start} → {end} ({nights} nuit(s))",
        "preview_none": "Aucun séjour à venir dans cette source.",
        "preview_more": "… et {more} autre(s)",
        "no_keypad": "pas de Keypad",
        "ref": "Réf. {key}",
        "cat_app": "compte de l'appli", "cat_keypad_code": "code Keypad", "cat_fob": "télécommande",
        "cat_badge": "badge NFC", "cat_other": "autre", "cat_fingerprint": "empreinte",
        "model_home_primary": "Maison principale",
        "model_home_rental": "Location",
        "model_account": "Compte Nuki Web",
        "model_lock_smartlock_1_2": "Smart Lock (1re / 2e gén.)",
        "model_lock_smartlock_3_4": "Smart Lock (3e / 4e gén.)",
        "model_lock_smartlock_5": "Smart Lock (5e gén.)",
        "model_lock_smartlock_5_go": "Smart Lock Go (5e gén.)",
        "model_lock_smartlock_5_pro": "Smart Lock Pro (5e gén.)",
        "model_lock_smartlock_5_ultra": "Smart Lock Ultra (5e gén.)",
        "model_lock_opener": "Nuki Opener",
        "model_lock_box": "Nuki Bridge",
        "model_lock_smartdoor": "Nuki Smart Door (porte connectée)",
        "child_home": "{who} est rentré(e) à {name} ({time}).",
        "child_home_late": "{who} est rentré(e) à {name} ({time}), après l'alerte de retard.",
        "child_home_presence": "{who} est arrivé(e) à {name} ({time}, d'après sa présence).",
        "child_late": "{who} n'est pas encore rentré(e) à {name} (retour prévu à {expected}).",
        "act_ack": "J'ai vu",
        "act_mark_home": "Marquer rentré(e)",
        "act_temp": "Créer un code {duration}",
        "act_lock_now": "Verrouiller maintenant",
        "act_autolock_off": "Désactiver le verrouillage auto",
        "auto_locked": "{name} : verrouillée automatiquement, plus personne à la maison.",
        "auto_door_open": "{name} : plus personne à la maison mais la porte est restée ouverte, je ne verrouille pas.",
        "auto_visitor": "{name} : plus personne de la famille, mais une personne de passage est sans doute encore là (estimation) : pas de verrouillage.",
        "auto_failed": "{name} : le verrouillage automatique a échoué (erreur Nuki).",
        "temp_not_synced": "Code temporaire « {label} » de {name} : absent de Nuki (non créé ou supprimé). Il n'ouvre pas la porte : recréez-le ou supprimez-le depuis la carte.",
        "temp_created": "Code temporaire créé pour {name} ({label}), valable jusqu'à {until}. Affichez-le dans la carte.",
        "temp_used": "Code temporaire « {label} » utilisé à {time} ({name}).",
        "temp_used_single": "Code temporaire « {label} » utilisé à {time} ({name}) : usage unique, il est supprimé.",
        "photo_no_camera": "Attention : la photo est activée mais aucune caméra n'est choisie — aucun cliché ne pourra être pris.",
        "photo_no_notify_target": "Attention : aucune cible de notification n'est définie (Options → Cibles des notifications).",
        "photo_notify_not_mobile": "Attention : les cibles de notification ne sont pas une appli mobile (par exemple un SMS). L'image ne pourra pas s'afficher. Choisissez un service d'appli, par exemple notify.mobile_app_iphone_papa.",
        "vacation_started": "{name} : mode vacances activé, {count} accès suspendus.",
        "vacation_ended": "{name} : mode vacances terminé, les accès sont rétablis.",
        "vacation_waiting": "{name} : {count} accès existants attendent (garde-fou : {limit} modifications par heure).",
        "vacation_skipped": "{name} : {count} accès existants non suspendus (option « gérer les accès existants » désactivée).",
    },
    "en": {
        "real_arrival": "Actual arrival detected at {name}.",
        "code_created": "Keypad code created for {name} (stay starting {date}).",
        "profile_pass": "{who}: passage at {time} ({name}).",
        "profile_pass_member": "Access {name}: passage recorded at {time}.",
        "family_arrived": "{who} arrived at {name}.",
        "family_left": "{who} left {name}.",
        "family_empty": "Nobody is home any more ({name}).",
        "out_of_hours": "{who}: passage at {time} outside the planned slot ({name}).",
        "missed_visit": "No visit seen: {who} was expected from {start} to {end} ({name}).",
        "who_existing": "Existing access",
        "type_effects_primary": (
            "The stay entities (Actual arrival, Next arrival, Reservations, Current stay, Occupancy and Occupied) "
            "will be removed; you get family presence, the last opening and the visitors view instead. "
            "The calendar and the iCal URL are kept (unused) so you can switch back. "
            "{guests} Access profiles and existing access are unchanged."),
        "type_effects_rental": (
            "The family presence entities will be removed; you get stays, guest occupancy and per-reservation codes. "
            "Then add a calendar or an iCal URL (Options → Attach a calendar). "
            "Access profiles and existing access are unchanged."),
        "type_rental": "Rental (guest stays)",
        "type_primary": "Primary home (family and visitors)",
        "type_guests": "{count} managed stay code(s) will be deleted on the next cycle.",
        "type_no_guests": "No managed stay code is active.",
        "door_left_open": "Door open for {minutes} min on lock …{lock}.",
        "door_locked_open": "Door opened while lock …{lock} is locked.",
        "arrival": "Arrival at {name}.",
        "departure": "Departure from {name}.",
        "unmanaged": "New authorization ({category}) detected on lock …{lock}, created outside Nuki Accès XA.",
        "unmanaged_persistent": "New authorization ({category}) on lock …{lock}, created outside Nuki Accès XA.",
        "invalid_attempts": "{count} refused access attempts on lock …{lock} within {minutes} min.",
        "stay": "Stay",
        "preview_item": "• {start} → {end} ({nights} night(s))",
        "preview_none": "No upcoming stay in this source.",
        "preview_more": "… and {more} more",
        "no_keypad": "no Keypad",
        "ref": "Ref. {key}",
        "cat_app": "app account", "cat_keypad_code": "Keypad code", "cat_fob": "fob",
        "cat_badge": "NFC badge", "cat_other": "other", "cat_fingerprint": "fingerprint",
        "model_home_primary": "Primary home",
        "model_home_rental": "Rental",
        "model_account": "Nuki Web account",
        "model_lock_smartlock_1_2": "Smart Lock (1st / 2nd gen)",
        "model_lock_smartlock_3_4": "Smart Lock (3rd / 4th gen)",
        "model_lock_smartlock_5": "Smart Lock (5th gen)",
        "model_lock_smartlock_5_go": "Smart Lock Go (5th gen)",
        "model_lock_smartlock_5_pro": "Smart Lock Pro (5th gen)",
        "model_lock_smartlock_5_ultra": "Smart Lock Ultra (5th gen)",
        "model_lock_opener": "Nuki Opener",
        "model_lock_box": "Nuki Bridge",
        "model_lock_smartdoor": "Nuki Smart Door",
        "child_home": "{who} is home at {name} ({time}).",
        "child_home_late": "{who} came home at {name} ({time}), after the late alert.",
        "child_home_presence": "{who} arrived at {name} ({time}, based on presence).",
        "child_late": "{who} is not home yet at {name} (expected back at {expected}).",
        "act_ack": "Got it",
        "act_mark_home": "Mark as home",
        "act_temp": "Create a {duration} code",
        "act_lock_now": "Lock now",
        "act_autolock_off": "Turn auto-lock off",
        "auto_locked": "{name}: locked automatically, nobody is home.",
        "auto_door_open": "{name}: nobody is home but the door was left open, not locking.",
        "auto_visitor": "{name}: no family left, but a visitor is probably still inside (estimate): not locking.",
        "auto_failed": "{name}: automatic locking failed (Nuki error).",
        "temp_not_synced": "Temporary code \"{label}\" of {name} is missing on Nuki (not created or removed). It does not open the door: retry or delete it from the card.",
        "temp_created": "Temporary code created for {name} ({label}), valid until {until}. Show it in the card.",
        "temp_used": "Temporary code \"{label}\" used at {time} ({name}).",
        "temp_used_single": "Temporary code \"{label}\" used at {time} ({name}): single use, it is being deleted.",
        "photo_no_camera": "Warning: entry photos are on but no camera is set — no snapshot can be taken.",
        "photo_no_notify_target": "Warning: no notification target is set (Options → Notification targets).",
        "photo_notify_not_mobile": "Warning: the notification targets are not a companion app (for example SMS). The image cannot be displayed. Pick a companion service, e.g. notify.mobile_app_iphone_papa.",
        "vacation_started": "{name}: vacation mode on, {count} accesses suspended.",
        "vacation_ended": "{name}: vacation mode over, accesses restored.",
        "vacation_waiting": "{name}: {count} existing accesses are waiting (guard: {limit} changes per hour).",
        "vacation_skipped": "{name}: {count} existing accesses not suspended (\"manage existing accesses\" option is off).",
    },
}


_WATCH_FR: dict[str, str] = {
    "who_unknown": "une personne non identifiée",
    "entry_photo": "📷 {who} : entrée à {time} ({name}).",
    "night_entry": "🌙 Entrée de nuit : {who} à {time} ({name}).",
    "night_entry_unknown": "🌙 Entrée de nuit non identifiée à {time} ({name}), {method}.",
    "night_started_locked": "🌙 Mode nuit ({name}) : la porte était déverrouillée, je l'ai verrouillée.",
    "night_started_open": "🌙 Mode nuit ({name}) : la porte est ouverte, je ne peux pas la verrouiller. Merci de la fermer.",
    "night_lock_failed": "🌙 Mode nuit ({name}) : verrouillage impossible (erreur Nuki).",
    "night_door_critical": "🚨 {name} : la porte est ouverte depuis {minutes} min en pleine nuit.",
    "m_keypad_code": "code Keypad", "m_fingerprint": "empreinte", "m_app": "appli", "m_fob": "télécommande",
    "m_badge": "badge", "m_unknown": "méthode inconnue", "m_other": "autre méthode",
    "report_title": "Bilan de la semaine : {name}",
    "report_none": "Aucune entrée enregistrée cette semaine.",
    "report_entries": "Entrées : {total} ({groups}).",
    "report_g_family": "famille {n}", "report_g_carers": "soignants {n}", "report_g_friends": "amis {n}",
    "report_g_services": "services {n}", "report_g_other": "autres {n}", "report_g_temp": "codes temporaires {n}",
    "report_g_unknown": "non identifiées {n}",
    "report_care": "Visites de soins : {done} faites sur {planned} prévues, {missed} manquée(s).",
    "report_care_item": "{label} {done}/{planned}",
    "report_flags": "Hors créneau : {outside}. De nuit : {night}.",
    "report_temp": "Codes temporaires : {created} créé(s), {used} utilisé(s).",
    "report_battery": "Batterie serrure …{lock} : {pct} %{eta}{keypad}.",
    "report_eta": ", environ {days} j restants",
    "report_keypad_critical": ", Keypad : critique",
    "report_battery_unknown": "Batterie serrure …{lock} : inconnue.",
    "battery_remind": "🔋 Serrure …{lock} : batterie à {pct} %, environ {days} jours restants (remplacement estimé le {date}).",
    "battery_critical": "🪫 Serrure …{lock} : batterie critique, remplacez les piles.",
    "keypad_battery_critical": "🪫 Keypad de la serrure …{lock} : batterie critique, remplacez les piles.",
}

_WATCH_EN: dict[str, str] = {
    "who_unknown": "an unidentified person",
    "entry_photo": "📷 {who}: entry at {time} ({name}).",
    "night_entry": "🌙 Night entry: {who} at {time} ({name}).",
    "night_entry_unknown": "🌙 Unidentified night entry at {time} ({name}), {method}.",
    "night_started_locked": "🌙 Night mode ({name}): the door was unlocked, I locked it.",
    "night_started_open": "🌙 Night mode ({name}): the door is open, I cannot lock it. Please close it.",
    "night_lock_failed": "🌙 Night mode ({name}): locking failed (Nuki error).",
    "night_door_critical": "🚨 {name}: the door has been open for {minutes} min in the middle of the night.",
    "m_keypad_code": "Keypad code", "m_fingerprint": "fingerprint", "m_app": "app", "m_fob": "fob",
    "m_badge": "badge", "m_unknown": "unknown method", "m_other": "other method",
    "report_title": "Weekly report: {name}",
    "report_none": "No entry recorded this week.",
    "report_entries": "Entries: {total} ({groups}).",
    "report_g_family": "family {n}", "report_g_carers": "carers {n}", "report_g_friends": "friends {n}",
    "report_g_services": "services {n}", "report_g_other": "other {n}", "report_g_temp": "temporary codes {n}",
    "report_g_unknown": "unidentified {n}",
    "report_care": "Care visits: {done} done out of {planned} planned, {missed} missed.",
    "report_care_item": "{label} {done}/{planned}",
    "report_flags": "Outside the slot: {outside}. At night: {night}.",
    "report_temp": "Temporary codes: {created} created, {used} used.",
    "report_battery": "Lock battery …{lock}: {pct}%{eta}{keypad}.",
    "report_eta": ", about {days} days left",
    "report_keypad_critical": ", Keypad: critical",
    "report_battery_unknown": "Lock battery …{lock}: unknown.",
    "battery_remind": "🔋 Lock …{lock}: battery at {pct}%, about {days} days left (replacement expected on {date}).",
    "battery_critical": "🪫 Lock …{lock}: battery critical, replace the batteries.",
    "keypad_battery_critical": "🪫 Keypad of lock …{lock}: battery critical, replace the batteries.",
}

_DOOR_FR: dict[str, str] = {
    "door_open_alert": "🚪 {name} : la porte est restée ouverte depuis {minutes} min.",
    "door_open_reminder": "🚪 {name} : la porte est toujours ouverte ({minutes} min).",
    "door_open_strong": "🚨 {name} : la porte est restée ouverte depuis {minutes} min ({reasons}).",
    "door_open_strong_reminder": "🚨 {name} : la porte est toujours ouverte ({minutes} min, {reasons}).",
    "door_reason_night": "mode nuit", "door_reason_away": "tout le monde est parti", "door_reason_vacation": "mode vacances",
    "door_reason_vacant": "logement vide",
    "act_door_ack": "Pris en compte", "act_door_snooze": "Reporter {minutes} min",
}
_DOOR_EN: dict[str, str] = {
    "door_open_alert": "🚪 {name}: the door has been left open for {minutes} min.",
    "door_open_reminder": "🚪 {name}: the door is still open ({minutes} min).",
    "door_open_strong": "🚨 {name}: the door has been left open for {minutes} min ({reasons}).",
    "door_open_strong_reminder": "🚨 {name}: the door is still open ({minutes} min, {reasons}).",
    "door_reason_night": "night mode", "door_reason_away": "everyone is away", "door_reason_vacation": "vacation mode",
    "door_reason_vacant": "vacant property",
    "act_door_ack": "Got it", "act_door_snooze": "Snooze {minutes} min",
}
_CLEAN_FR: dict[str, str] = {
    "cleaner_created": "🧹 {name} : code ménage créé, valable le {date} de {start} à {end}.",
    "cleaner_deleted": "🧹 {name} : code ménage supprimé (créneau terminé).",
    "cleaner_blocked": "🧹 {name} : code ménage non créé (limite de codes ou garde-fou horaire), nouvel essai au prochain cycle.",
    "cleaner_skipped": "🧹 {name} : pas de code ménage pour le séjour du {date}.",
}
_CLEAN_EN: dict[str, str] = {
    "cleaner_created": "🧹 {name}: cleaning code created, valid on {date} from {start} to {end}.",
    "cleaner_deleted": "🧹 {name}: cleaning code deleted (slot over).",
    "cleaner_blocked": "🧹 {name}: cleaning code not created (code limit or hourly guard), will retry on the next cycle.",
    "cleaner_skipped": "🧹 {name}: no cleaning code for the stay of {date}.",
}

MESSAGES["fr"].update(_WATCH_FR)
MESSAGES["fr"].update(_DOOR_FR)
MESSAGES["fr"].update(_CLEAN_FR)
MESSAGES["en"].update(_DOOR_EN)
MESSAGES["en"].update(_CLEAN_EN)
MESSAGES["en"].update(_WATCH_EN)
MESSAGES["de"] = dict(_DE)
MESSAGES["it"] = dict(_IT)
MESSAGES["nl"] = dict(_NL)

SUPPORTED_LANGUAGES = ("fr", "en", "de", "it", "nl")


def norm_lang(lang: Any) -> str:
    """``fr``, ``de``, ``it``, ``nl`` ou ``en`` (repli) d'après un code de langue Home Assistant (``de``, ``it-IT``, ``fr_FR``…)."""
    code = str(lang or "").lower()[:2]
    return code if code in SUPPORTED_LANGUAGES else "en"


def tr(lang: Any, msg_id: str, /, **kwargs: Any) -> str:
    """Texte traduit ; une clé inconnue retourne la clé (jamais d'exception dans une notification).

    ``msg_id`` est positionnel seulement : un champ ``{key}`` (référence du séjour) peut donc être passé en argument nommé.
    """
    text = MESSAGES[norm_lang(lang)].get(msg_id) or MESSAGES["en"].get(msg_id)
    if text is None:
        return msg_id
    try:
        return text.format(**kwargs)
    except (KeyError, IndexError):
        return text


def category_label(lang: Any, category: str) -> str:
    return MESSAGES[norm_lang(lang)].get(f"cat_{category}") or category


def short_date(lang: Any, value: date | datetime) -> str:
    """``20/12`` en français, ``12/20`` → ``20 Dec`` en anglais (mois en lettres : pas d'ambiguïté jour/mois)."""
    code = norm_lang(lang)
    if code == "de":
        return f"{value:%d.%m.}"
    if code == "nl":
        return f"{value:%d-%m}"
    if code in ("fr", "it"):
        return f"{value:%d/%m}"
    return f"{value.day} {value:%b}"


def method_label(lang: Any, method: str | None) -> str:
    return tr(lang, f"m_{method}") if method and f"m_{method}" in MESSAGES["en"] else tr(lang, "m_unknown")


def weekly_text(lang: Any, report: dict[str, Any], name: str) -> tuple[str, str]:
    """Titre et corps du bilan de la semaine : compteurs et libellés de profils, jamais de code ni de nom Nuki."""
    lines: list[str] = []
    if not report.get("total"):
        lines.append(tr(lang, "report_none"))
    else:
        groups = ", ".join(
            tr(lang, f"report_g_{g}", n=n) for g, n in (report.get("groups") or {}).items() if n)
        lines.append(tr(lang, "report_entries", total=report["total"], groups=groups))
    care = report.get("care") or []
    if care:
        t = report.get("care_totals") or {}
        item = "; ".join(tr(lang, "report_care_item", label=c["label"], done=c["done"], planned=c["planned"]) for c in care)
        lines.append(tr(lang, "report_care", done=t.get("done", 0), planned=t.get("planned", 0), missed=t.get("missed", 0))
                     + f" ({item})")
    lines.append(tr(lang, "report_flags", outside=report.get("outside", 0), night=report.get("night", 0)))
    temp = report.get("temp") or {}
    if temp.get("created") or temp.get("used"):
        lines.append(tr(lang, "report_temp", created=temp.get("created", 0), used=temp.get("used", 0)))
    for b in report.get("batteries") or []:
        if b.get("pct") is None:
            lines.append(tr(lang, "report_battery_unknown", lock=b.get("lock", "")))
            continue
        eta = tr(lang, "report_eta", days=int(b["days"])) if b.get("days") is not None else ""
        keypad = tr(lang, "report_keypad_critical") if b.get("keypad_critical") else ""
        lines.append(tr(lang, "report_battery", lock=b.get("lock", ""), pct=b["pct"], eta=eta, keypad=keypad))
    return tr(lang, "report_title", name=name), "\n".join(lines)
