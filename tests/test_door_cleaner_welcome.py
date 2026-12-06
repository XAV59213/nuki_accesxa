"""0.13.0 — porte restée ouverte, code ménage par séjour, message d'accueil (modules purs, sans Home Assistant)."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


from custom_components.nuki_accesxa import doorwatch as dw, housekeeping as hk, welcome as wl
from custom_components.nuki_accesxa.codes import managed_name, parse_managed, reservation_key
from custom_components.nuki_accesxa.ical import Reservation
from custom_components.nuki_accesxa.rotation import to_nuki_date
from custom_components.nuki_accesxa.welcome_texts import DEFAULT_TEMPLATES

TZ = ZoneInfo("Europe/Paris")
T0 = datetime(2026, 12, 8, 12, 0, tzinfo=TZ)


# ------------------------------------------------------------------------------------------ porte restée ouverte
def test_door_settings_defaults_bounds_and_global_delay():
    s = dw.parse_settings({}, global_delay=7)
    assert (s.delay_min, s.remind_min, s.remind_max, s.snooze_min, s.strong, s.strong_delay_min, s.notify) == (7, 10, 6, 30, True, 2, True)
    big = dw.parse_settings({"door_left_open_min": 9999, "door_remind_min": -4, "door_snooze_min": 1, "door_strong_delay_min": "x"})
    assert big.delay_min == 240 and big.remind_min == 0 and big.snooze_min == 5 and big.strong_delay_min == 2


def test_door_alert_then_reminders_up_to_the_maximum():
    s = dw.parse_settings({"door_left_open_min": 5, "door_remind_min": 10, "door_remind_max": 2})
    rec, opened = dw.fresh_record(), T0
    assert dw.decide(opened, T0 + timedelta(minutes=4), s, False, rec) is None  # délai pas atteint
    d = dw.decide(opened, T0 + timedelta(minutes=5), s, False, rec)
    assert d == dw.Decision("alert", "alert")
    rec = dw.apply_decision(rec, d, T0 + timedelta(minutes=5))
    assert dw.decide(opened, T0 + timedelta(minutes=14), s, False, rec) is None  # intervalle pas atteint
    for n, minute in enumerate((15, 25), start=1):
        d = dw.decide(opened, T0 + timedelta(minutes=minute), s, False, rec)
        assert d == dw.Decision("reminder", "alert")
        rec = dw.apply_decision(rec, d, T0 + timedelta(minutes=minute))
        assert rec["reminders"] == n
    assert dw.decide(opened, T0 + timedelta(minutes=60), s, False, rec) is None  # maximum atteint


def test_door_without_reminders_alerts_once():
    s = dw.parse_settings({"door_left_open_min": 3, "door_remind_min": 0})
    rec = dw.apply_decision(dw.fresh_record(), dw.decide(T0, T0 + timedelta(minutes=3), s, False, dw.fresh_record()), T0)
    assert dw.decide(T0, T0 + timedelta(hours=3), s, False, rec) is None


def test_strong_alert_is_earlier_escalates_and_reminds_faster():
    s = dw.parse_settings({"door_left_open_min": 10, "door_remind_min": 10, "door_strong_delay_min": 2})
    assert dw.threshold(s, True) == timedelta(minutes=2) and dw.threshold(s, False) == timedelta(minutes=10)
    assert dw.remind_interval(s, True) == timedelta(minutes=5)
    # alerte normale déjà envoyée, puis le contexte devient à risque : escalade immédiate
    rec = dw.apply_decision(dw.fresh_record(), dw.Decision("alert", "alert"), T0 + timedelta(minutes=10))
    assert dw.decide(T0, T0 + timedelta(minutes=11), s, True, rec) == dw.Decision("escalation", "strong")
    # le délai renforcé n'est jamais plus long que le délai normal
    assert dw.threshold(dw.parse_settings({"door_left_open_min": 1, "door_strong_delay_min": 30}), True) == timedelta(minutes=1)
    # désactivée : jamais renforcée
    off = dw.parse_settings({"door_left_open_min": 10, "door_strong_alert": False})
    assert dw.threshold(off, True) == timedelta(minutes=10) and dw.decide(T0, T0 + timedelta(minutes=3), off, True, dw.fresh_record()) is None


def test_acknowledge_and_snooze():
    s = dw.parse_settings({"door_left_open_min": 1, "door_remind_min": 5})
    rec = dw.apply_decision(dw.fresh_record(), dw.Decision("alert", "alert"), T0)
    acked = dw.acknowledge(rec, T0)
    assert acked["ack"] is True and dw.decide(T0, T0 + timedelta(hours=2), s, False, acked) is None
    snoozed = dw.acknowledge(rec, T0 + timedelta(minutes=2), snooze_minutes=30)
    assert snoozed["ack"] is False
    assert dw.decide(T0, T0 + timedelta(minutes=20), s, False, snoozed) is None
    assert dw.decide(T0, T0 + timedelta(minutes=33), s, False, snoozed) == dw.Decision("reminder", "alert")


def test_door_reasons_are_a_closed_list():
    assert dw.clean_reasons(["vacant", "Jean Dupont", "night", "night"]) == ["night", "vacant"]
    assert dw.clean_reasons(None) == []


def test_door_left_open_state_is_independent_of_acknowledgement():
    s = dw.parse_settings({"door_left_open_min": 5})
    assert dw.is_left_open(T0, T0 + timedelta(minutes=5), s, False) and not dw.is_left_open(None, T0, s, False)


# ------------------------------------------------------------------------------------------ code ménage par séjour
def stay(uid: str, start: datetime, end: datetime) -> Reservation:
    return Reservation(uid, start, end)


def cleaner_settings(**kw) -> hk.CleanerSettings:
    return hk.parse_settings({"cleaner_enabled": True, **kw})


def auth_for(prop: str, uid: str, start: datetime, end: datetime, n: int = 1) -> dict:
    name = managed_name("NA-", hk.cleaner_key(prop, uid), hk.KIND)
    return {"id": f"{n:024x}", "type": 13, "name": name, "allowedFromDate": to_nuki_date(start), "allowedUntilDate": to_nuki_date(end)}


LONG = hk.parse_settings({"cleaner_enabled": True, "cleaner_max_hours": 72})


def plan(now, stays, auths=(), s=None, **kw):
    kw.setdefault("skipped", set())
    kw.setdefault("foreign", set())
    kw.setdefault("soft_limit", 190)
    return hk.plan_cleaner(now, "maison", stays, list(auths), s or LONG, prefix="NA-", **kw)


A = stay("a", datetime(2026, 12, 1, 16, tzinfo=TZ), datetime(2026, 12, 8, 10, tzinfo=TZ))
B = stay("b", datetime(2026, 12, 10, 16, tzinfo=TZ), datetime(2026, 12, 14, 10, tzinfo=TZ))


def test_cleaner_settings_defaults_and_disabled_by_default():
    assert hk.parse_settings({}).enabled is False
    s = cleaner_settings()
    assert (s.after_min, s.before_min, s.default_hours, s.max_hours, s.notify) == (30, 60, 4, 12, True)
    assert cleaner_settings(cleaner_after_min=9999).after_min == 720


def test_window_runs_from_departure_to_next_arrival_minus_margin_with_cap():
    s = cleaner_settings(cleaner_max_hours=999)
    w = {x.stay_key: x for x in hk.windows("maison", [A, B], s)}
    a = w[reservation_key("maison", "a")]
    assert a.start == datetime(2026, 12, 8, 10, 30, tzinfo=TZ) and a.end == datetime(2026, 12, 10, 10, 30, tzinfo=TZ) and a.has_next  # plafonné à 48 h (maximum réglable)
    # sans séjour suivant : durée par défaut ; plafond respecté
    b = w[reservation_key("maison", "b")]
    assert b.start == datetime(2026, 12, 14, 10, 30, tzinfo=TZ) and b.end == datetime(2026, 12, 14, 14, 30, tzinfo=TZ) and not b.has_next
    capped = {x.stay_key: x for x in hk.windows("maison", [A, B], cleaner_settings())}[reservation_key("maison", "a")]
    assert capped.end - capped.start == timedelta(hours=12)


def test_window_too_short_and_overlap_have_no_code():
    c = stay("c", datetime(2026, 12, 8, 10, 30, tzinfo=TZ), datetime(2026, 12, 9, 10, tzinfo=TZ))
    w = {x.stay_key: x for x in hk.windows("maison", [A, c], cleaner_settings())}
    assert w[reservation_key("maison", "a")].reason == "too_short"
    d = stay("d", datetime(2026, 12, 7, 16, tzinfo=TZ), datetime(2026, 12, 9, 10, tzinfo=TZ))
    w = {x.stay_key: x for x in hk.windows("maison", [A, d], cleaner_settings())}
    assert w[reservation_key("maison", "a")].reason == "overlap"


def test_nothing_before_the_departure_then_a_create_named_msj():
    assert plan(datetime(2026, 12, 7, 12, tzinfo=TZ), [A, B]).creates == []
    p = plan(datetime(2026, 12, 8, 11, tzinfo=TZ), [A, B])
    assert len(p.creates) == 1 and p.creates[0].name.startswith("NA-MSJ-")
    assert parse_managed("NA-", p.creates[0].name) == ("stay_cleaning", hk.cleaner_key("maison", "a"))
    assert p.creates[0].allowed_from == datetime(2026, 12, 8, 10, 30, tzinfo=TZ)


def test_existing_code_is_kept_updated_then_deleted_after_the_window():
    win = {x.stay_key: x for x in hk.windows("maison", [A, B], LONG)}[reservation_key("maison", "a")]
    ok = auth_for("maison", "a", win.start, win.end)
    assert plan(datetime(2026, 12, 9, 12, tzinfo=TZ), [A, B], [ok]).creates == []
    assert not plan(datetime(2026, 12, 9, 12, tzinfo=TZ), [A, B], [ok]).updates
    late = auth_for("maison", "a", win.start, win.end + timedelta(hours=3))
    p = plan(datetime(2026, 12, 9, 12, tzinfo=TZ), [A, B], [late])
    assert len(p.updates) == 1 and p.updates[0].allowed_until == win.end
    ended = plan(datetime(2026, 12, 10, 15, 30, tzinfo=TZ), [A, B], [ok])
    assert [d.reason for d in ended.deletes] == ["ended"]


def test_skipped_stay_has_no_code_and_removes_an_existing_one():
    key = reservation_key("maison", "a")
    win = {x.stay_key: x for x in hk.windows("maison", [A, B], LONG)}[key]
    assert plan(datetime(2026, 12, 8, 11, tzinfo=TZ), [A, B], skipped={key}).creates == []
    p = plan(datetime(2026, 12, 9, 12, tzinfo=TZ), [A, B], [auth_for("maison", "a", win.start, win.end)], skipped={key})
    assert [d.reason for d in p.deletes] == ["skipped"]


def test_disabled_removes_codes_and_foreign_cleaner_codes_are_never_touched():
    win = {x.stay_key: x for x in hk.windows("maison", [A, B], LONG)}[reservation_key("maison", "a")]
    mine = auth_for("maison", "a", win.start, win.end, 1)
    other = auth_for("autre", "z", win.start, win.end, 2)
    off = plan(datetime(2026, 12, 9, 12, tzinfo=TZ), [A, B], [mine, other], s=hk.parse_settings({}), foreign={hk.cleaner_key("autre", "z")})
    assert [d.reason for d in off.deletes] == ["disabled"]
    orphan = plan(datetime(2026, 12, 9, 12, tzinfo=TZ), [A, B], [other])
    assert [d.reason for d in orphan.deletes] == ["cancelled"]  # sans la liste « étrangers », le code d'un séjour inconnu est annulé


def test_soft_limit_blocks_creation_and_never_exceeds_190():
    p = plan(datetime(2026, 12, 8, 11, tzinfo=TZ), [A, B], count=190)
    assert p.creates == [] and p.blocked_by_guard == [reservation_key("maison", "a")]
    assert plan(datetime(2026, 12, 8, 11, tzinfo=TZ), [A, B], count=189).creates


def test_mass_delete_guard_and_hourly_budget():
    stays = [stay(f"s{i}", datetime(2026, 12, 1 + i, 16, tzinfo=TZ), datetime(2026, 12, 2 + i, 10, tzinfo=TZ)) for i in range(5)]
    auths = [auth_for("maison", f"x{i}", T0, T0 + timedelta(days=3), i + 1) for i in range(4)]  # codes sans séjour : annulations
    p = plan(datetime(2026, 12, 9, 12, tzinfo=TZ), stays, auths)
    assert hk.guard_mass_delete(p) is True and p.deletes == []
    big = plan(datetime(2026, 12, 8, 11, tzinfo=TZ), [A, B])
    big.creates = big.creates * 7
    hk.apply_budget(big, 5)
    assert len(big.creates) == 5 and big.deferred == 2
    hk.apply_budget(big, 0)
    assert big.creates == []


def test_stay_status_labels():
    w = hk.windows("maison", [A, B], LONG)[0]
    base = dict(enabled=True, skipped=False, present=False, pending=False, blocked=False)
    assert hk.stay_status(datetime(2026, 12, 7, tzinfo=TZ), w, **base) == "waiting"
    assert hk.stay_status(datetime(2026, 12, 8, 11, tzinfo=TZ), w, **base) == "pending"
    assert hk.stay_status(datetime(2026, 12, 8, 11, tzinfo=TZ), w, **{**base, "blocked": True}) == "blocked"
    assert hk.stay_status(datetime(2026, 12, 9, tzinfo=TZ), w, **{**base, "present": True}) == "active"
    assert hk.stay_status(datetime(2026, 12, 11, tzinfo=TZ), w, **base) == "ended"
    assert hk.stay_status(datetime(2026, 12, 9, tzinfo=TZ), w, **{**base, "skipped": True}) == "skipped"
    assert hk.stay_status(datetime(2026, 12, 9, tzinfo=TZ), w, **{**base, "enabled": False}) == "off"


# ------------------------------------------------------------------------------------------ message d'accueil
VALUES = {"prenom": "Camille", "logement": "Gîte démo", "arrivee_date": "mardi 8 décembre", "arrivee_heure": "16h",
          "depart_date": "samedi 12 décembre", "depart_heure": "10h", "nuits": "4", "adresse": "1 rue Fictive", "instructions": "Boîte grise",
          "wifi": "Réseau démo", "code": "[code non inclus]"}


def test_default_templates_render_with_every_known_field_and_mask_the_code():
    for lang in ("fr", "en"):
        text, unknown = wl.render(DEFAULT_TEMPLATES[lang], VALUES)
        assert unknown == [] and "Camille" in text and "[code non inclus]" in text and "{" not in text
    assert wl.has_code_field(DEFAULT_TEMPLATES["fr"])


def test_render_supports_english_aliases_and_reports_unknown_placeholders_without_executing_anything():
    text, unknown = wl.render("Hi {first_name}, {arrival_date}. {nope} {__class__} {0}", VALUES)
    assert text.startswith("Hi Camille, mardi 8 décembre.") and unknown == ["nope", "__class__"]
    assert "{nope}" in text
    text2, _ = wl.render("{% set x = 1 %}{{ states('sensor.x') }}", VALUES)
    assert "states" in text2  # Jinja n'est jamais interprété


def test_first_name_ignores_generic_titles_and_capitalises():
    ign = ("Not available",)
    assert wl.first_name("Reserved") is None and wl.first_name("Airbnb (Not available)", ign) is None
    assert wl.first_name("Booking.com") is None and wl.first_name("") is None and wl.first_name(None) is None
    assert wl.first_name("Reserved (jean-pierre Martin)") == "Jean-Pierre"
    assert wl.first_name("camille") == "Camille"
    assert wl.first_name("12345 / ###") is None


def test_dates_and_times_in_both_languages():
    d = datetime(2026, 12, 8, 16, 30)
    assert wl.fmt_date("fr", d) == "mardi 8 décembre" and wl.fmt_date("en", d) == "Tuesday, December 8"
    assert wl.fmt_time("fr", d) == "16h30" and wl.fmt_time("fr", d.replace(minute=0)) == "16h"
    assert wl.fmt_time("en", d) == "4:30 PM" and wl.fmt_time("en", d.replace(hour=0)) == "12:30 AM"


def test_text_is_cleaned_and_bounded():
    assert wl.clean_text("  a\r\nb  ", 10) == "a\nb" and len(wl.clean_text("x" * 5000, 600)) == 600
    text, _ = wl.render("a\n\n\n\n\nb   \nc", VALUES)
    assert text == "a\n\nb\nc"


def test_welcome_texts_module_has_no_secret_looking_default():
    for lang, text in DEFAULT_TEMPLATES.items():
        assert not re.search(r"\b\d{6}\b", text), lang
