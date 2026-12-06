"""Sécurité de nuit, bilan de la semaine, batterie anticipée, photos : règles pures (données fictives)."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from custom_components.nuki_accesxa.homewatch import (
    add_battery_point, battery_reminder_due, build_report, care_summary, door_open_critical, estimate_battery,
    expired, in_night, is_night_at, make_entry, new_photo_id, night_id, night_should_alert, night_window,
    orphan_files, photos_to_purge, report_due, trim_entries, valid_photo_id,
)
from custom_components.nuki_accesxa.household import Sched

PARIS = ZoneInfo("Europe/Paris")
UTC = timezone.utc


def _t(day: int, hh: int, mm: int = 0) -> datetime:
    """Décembre 2026 (heure de Paris)."""
    return datetime(2026, 12, day, hh, mm, tzinfo=PARIS)


# ---------------------------------------------------------------- nuit
def test_night_window_crossing_midnight():
    s, e = night_window("23:00", "06:00")
    assert (s, e) == (1380, 360)
    assert in_night(23 * 60, s, e) and in_night(0, s, e) and in_night(5 * 60 + 59, s, e)
    assert not in_night(6 * 60, s, e) and not in_night(12 * 60, s, e) and not in_night(22 * 60 + 59, s, e)


def test_night_window_same_day_and_empty():
    assert in_night(2 * 60, 1 * 60, 5 * 60) and not in_night(5 * 60, 1 * 60, 5 * 60)
    assert not in_night(0, 600, 600)  # début = fin : aucune nuit


def test_night_window_defaults_on_garbage():
    assert night_window("x", None) == (23 * 60, 6 * 60)


def test_night_id_is_the_start_date():
    s, e = night_window("23:00", "06:00")
    assert night_id(_t(6, 23, 30), s, e) == "2026-12-06"
    assert night_id(_t(7, 2, 0), s, e) == "2026-12-06"  # après minuit : la nuit a commencé la veille
    assert night_id(_t(7, 12, 0), s, e) is None


def test_is_night_at_converts_timezone():
    s, e = night_window("23:00", "06:00")
    assert is_night_at(datetime(2026, 12, 6, 22, 30, tzinfo=UTC), PARIS, s, e)  # 23:30 à Paris
    assert not is_night_at(datetime(2026, 12, 6, 12, 0, tzinfo=UTC), PARIS, s, e)


def test_night_alert_rules():
    fam = {"family": True, "person": "person.a"}
    assert not night_should_alert(fam, alert_family=False, silent_persons=[])
    assert night_should_alert(fam, alert_family=True, silent_persons=[])
    assert not night_should_alert(fam, alert_family=True, silent_persons=["person.a"])
    assert night_should_alert({"family": False, "person": None}, alert_family=False, silent_persons=["person.a"])


def test_door_open_critical_only_once():
    now = _t(6, 23, 40).astimezone(UTC)
    opened = now - timedelta(minutes=11)
    assert door_open_critical(opened, now, 10, False)
    assert not door_open_critical(opened, now, 10, True)
    assert not door_open_critical(now - timedelta(minutes=3), now, 10, False)
    assert not door_open_critical(None, now, 10, False)


def test_report_due_same_day_catch_up():
    assert report_due(_t(6, 19, 0), "sun", "19:00", None)  # dimanche 6 décembre 2026
    assert not report_due(_t(6, 18, 59), "sun", "19:00", None)
    assert report_due(_t(6, 21, 30), "sun", "19:00", None)  # rattrapage après redémarrage
    assert not report_due(_t(6, 21, 30), "sun", "19:00", _t(6, 19, 1).isoformat())
    assert report_due(_t(13, 19, 0), "sun", "19:00", _t(6, 19, 1).isoformat())
    assert not report_due(_t(7, 19, 0), "sun", "19:00", None)  # lundi


# ---------------------------------------------------------------- photos
def test_photo_ids_are_unguessable_and_validated():
    a, b = new_photo_id(), new_photo_id()
    assert a != b and valid_photo_id(a) and len(a) == 20
    for bad in ("../etc/passwd", "ABC", "", None, "x" * 20, a + "a", 12):
        assert not valid_photo_id(bad)


def test_photo_retention():
    now = _t(6, 12).astimezone(UTC)
    assert expired((now - timedelta(days=7, minutes=1)).isoformat(), now, 7)
    assert not expired((now - timedelta(days=6)).isoformat(), now, 7)
    assert expired("garbage", now, 7)
    entries = [
        {"photo": "a" * 20, "at": (now - timedelta(days=9)).isoformat()},
        {"photo": "b" * 20, "at": (now - timedelta(days=1)).isoformat()},
        {"photo": None, "at": (now - timedelta(days=30)).isoformat()},
    ]
    assert photos_to_purge(entries, now, 7) == ["a" * 20]


def test_orphan_files_only_matches_our_names():
    known = ["a" * 20]
    names = ["a" * 20 + ".jpg", "b" * 20 + ".jpg", "notes.txt", "photo.jpg", "../x.jpg"]
    assert orphan_files(names, known) == ["b" * 20 + ".jpg"]


# ---------------------------------------------------------------- entrées et bilan
def _entry(when, **kw):
    base = dict(pid="p1", lock="1234567", kind="family", profile_id="pf1", label="Famille", person=None,
                family=True, method="keypad", temp=False, outside=False, night=False)
    base.update(kw)
    return make_entry(when=when.astimezone(UTC), **base)


def test_entry_has_only_labels_and_a_short_lock_suffix():
    e = _entry(_t(5, 10))
    assert e["lock"] == "4567" and e["photo"] is None and e["group"] == "family"
    assert "code" not in " ".join(e).lower()
    assert _entry(_t(5, 10), temp=True, kind=None, profile_id=None)["group"] == "temp"
    assert _entry(_t(5, 10), kind=None, profile_id=None)["group"] == "unknown"


def test_trim_entries_limit_and_age():
    now = _t(6, 12).astimezone(UTC)
    old = _entry(_t(6, 12) - timedelta(days=200))
    items = [old] + [_entry(_t(6, 12) - timedelta(minutes=i)) for i in range(10)]
    out = trim_entries(items, 5, now)
    assert len(out) == 5 and old not in out


def test_care_summary_done_and_missed():
    # lundi→dimanche ; infirmière lun/mer/ven 08:00-09:00 ; on est dimanche 6 décembre 19:00
    sched = Sched(("mon", "wed", "fri"), 8 * 60, 9 * 60)
    prof = [{"id": "pf2", "label": "Infirmière", "kind": "nurse", "sched": sched},
            {"id": "pf1", "label": "Famille", "kind": "family", "sched": sched}]
    # semaine du 30/11 au 06/12 : lun 30, mer 2, ven 4 → 3 créneaux ; passages lun et ven seulement
    monday = datetime(2026, 11, 30, 8, 10, tzinfo=PARIS)
    entries = [_entry(monday, kind="nurse", profile_id="pf2"), _entry(_t(4, 7, 30), kind="nurse", profile_id="pf2")]
    out = care_summary(prof, entries, _t(6, 19), PARIS)
    assert out == [{"id": "pf2", "label": "Infirmière", "kind": "nurse", "planned": 3, "done": 2, "missed": 1}]


def test_care_summary_ignores_unfinished_slot_today():
    sched = Sched(("sun",), 20 * 60, 21 * 60)
    prof = [{"id": "pf2", "label": "Ménage", "kind": "cleaning", "sched": sched}]
    assert care_summary(prof, [], _t(6, 19), PARIS) == []  # le créneau de ce soir n'est pas terminé
    assert care_summary(prof, [], _t(6, 22), PARIS)[0]["missed"] == 1


def test_build_report_counts_groups_night_outside_and_temp():
    now = _t(6, 19).astimezone(UTC)
    nurse = {"id": "pf2", "label": "Infirmière", "kind": "nurse", "sched": Sched(("tue",), 8 * 60, 9 * 60)}
    fam = {"id": "pf1", "label": "Famille", "kind": "family", "sched": None}
    entries = [
        _entry(_t(1, 8, 5), kind="nurse", profile_id="pf2", label="x", family=False),
        _entry(_t(2, 18), kind="family", profile_id="pf1"),
        _entry(_t(3, 18), kind="family", profile_id="pf1"),
        _entry(_t(4, 2, 0), kind="family", profile_id="pf1", night=True),
        _entry(_t(5, 14), kind="cleaning", profile_id="pf3", outside=True, family=False, label="Ménage"),
        _entry(_t(5, 15), kind=None, profile_id=None, temp=True, family=False, label="Plombier"),
        _entry(_t(5, 16), kind=None, profile_id=None, family=False, label=None),
        _entry(_t(6, 19, 30), kind="family", profile_id="pf1"),  # dans le futur : ignorée
        _entry(_t(6, 19) - timedelta(days=9), kind="family", profile_id="pf1"),  # trop ancienne
    ]
    rep = build_report(now, PARIS, entries, [nurse, fam], temp_created=2,
                       batteries=[{"lock": "4567", "pct": 61, "critical": False, "days": 40.0}])
    assert rep["total"] == 7
    assert rep["groups"]["family"] == 3 and rep["groups"]["carers"] == 1 and rep["groups"]["services"] == 1
    assert rep["groups"]["temp"] == 1 and rep["groups"]["unknown"] == 1
    assert rep["night"] == 1 and rep["outside"] == 1
    assert rep["temp"] == {"created": 2, "used": 1}
    assert rep["care_totals"] == {"planned": 1, "done": 1, "missed": 0}
    assert rep["profiles"][0]["label"] == "Famille" and rep["profiles"][0]["count"] == 3
    assert rep["batteries"][0]["pct"] == 61


def test_report_holds_no_secret_shape():
    rep = build_report(_t(6, 19).astimezone(UTC), PARIS, [_entry(_t(5, 9))], [])
    blob = repr(rep)
    assert "person." not in blob and "profile_id" not in repr(rep["groups"])


# ---------------------------------------------------------------- batterie
def _series(start_pct, per_day, days, *, step_h=12, begin=None, now=None):
    now = now or _t(6, 12).astimezone(UTC)
    begin = begin or now - timedelta(days=days)
    pts, t, i = [], begin, 0
    while t <= now:
        pts.append([t.isoformat(), round(start_pct - per_day * (t - begin).total_seconds() / 86400)])
        t += timedelta(hours=step_h)
        i += 1
    return pts, now


def test_battery_linear_estimate():
    pts, now = _series(90, 0.5, 40)  # 90 % → 70 % en 40 jours : 0,5 %/jour
    est = estimate_battery(pts, now, window_days=60)
    assert est["reason"] == "ok" and est["pct"] == 70
    assert 105 <= est["days"] <= 115  # (70-15)/0,5 = 110 jours
    assert est["date"] and datetime.fromisoformat(est["date"]) > now


def test_battery_too_little_data():
    now = _t(6, 12).astimezone(UTC)
    assert estimate_battery([], now)["reason"] == "no_data"
    few = [[(now - timedelta(days=d)).isoformat(), 80 - d] for d in (4, 2, 0)]
    est = estimate_battery(few, now)
    assert est["reason"] == "few_points" and est["days"] is None and est["date"] is None
    short = [[(now - timedelta(hours=h)).isoformat(), 80] for h in (40, 30, 20, 10, 0)]
    assert estimate_battery(short, now)["reason"] == "short_span"


def test_battery_flat_and_low():
    pts, now = _series(80, 0.0, 30)
    assert estimate_battery(pts, now)["reason"] == "flat"
    low = [[(now - timedelta(days=d)).isoformat(), 14] for d in range(10, -1, -1)]
    est = estimate_battery(low, now)
    assert est["reason"] == "low" and est["days"] == 0.0


def test_battery_swap_resets_the_trend():
    now = _t(6, 12).astimezone(UTC)
    old, _ = _series(40, 0.8, 30, now=now - timedelta(days=10), begin=now - timedelta(days=40))  # tombe vers ~16
    new, _ = _series(100, 0.25, 8, now=now, begin=now - timedelta(days=8))
    est = estimate_battery(old + new, now, window_days=60)
    assert est["swap"] is True and est["reason"] == "ok"
    assert est["pct"] >= 97 and est["days"] > 200  # tendance de la pile neuve (0,25 %/jour), pas l'ancienne
    # sans réinitialisation, l'ancienne tendance aurait donné quelques jours
    without = estimate_battery(old, now - timedelta(days=10), window_days=60)
    assert without["days"] < 10


def test_battery_window_ignores_old_history():
    now = _t(6, 12).astimezone(UTC)
    old, _ = _series(95, 2.0, 40, now=now - timedelta(days=50), begin=now - timedelta(days=90))
    new, _ = _series(60, 0.3, 30, now=now)
    est = estimate_battery(old + new, now, window_days=30)
    assert est["reason"] == "ok" and est["days"] > 100


def test_add_battery_point_rules():
    now = _t(6, 12).astimezone(UTC)
    pts: list = []
    assert add_battery_point(pts, now, 80)
    assert not add_battery_point(pts, now + timedelta(hours=1), 80)  # trop proche, pas de changement
    assert add_battery_point(pts, now + timedelta(hours=1), 77)  # changement ≥ 2 points
    assert add_battery_point(pts, now + timedelta(hours=8), 77)
    assert not add_battery_point(pts, now + timedelta(days=1), 90, charging=True)  # pas pendant la charge
    assert not add_battery_point(pts, now + timedelta(days=1), None)
    assert not add_battery_point(pts, now + timedelta(days=1), 140)
    assert not add_battery_point(pts, now + timedelta(days=1), True)
    assert len(pts) == 3


def test_add_battery_point_prunes_old_points():
    now = _t(6, 12).astimezone(UTC)
    pts = [[(now - timedelta(days=200)).isoformat(), 90]]
    add_battery_point(pts, now, 50)
    assert len(pts) == 1 and pts[0][1] == 50


def test_battery_reminder_window():
    now = _t(6, 12).astimezone(UTC)
    assert battery_reminder_due({"days": 6.0}, 7, None, now)
    assert not battery_reminder_due({"days": 8.0}, 7, None, now)
    assert not battery_reminder_due({"days": None}, 7, None, now)
    assert not battery_reminder_due({"days": 3.0}, 7, (now - timedelta(days=1)).isoformat(), now)
    assert battery_reminder_due({"days": 3.0}, 7, (now - timedelta(days=4)).isoformat(), now)


# --------------------------------------------------------------------------- textes (messages.py)
def test_weekly_text_is_bilingual_and_contains_only_counters_and_profile_labels() -> None:
    from custom_components.nuki_accesxa.messages import method_label, weekly_text
    report = {
        "total": 6, "groups": {"family": 3, "carers": 2, "unknown": 1},
        "care": [{"label": "Infirmière", "done": 5, "planned": 7, "missed": 2}], "care_totals": {"done": 5, "planned": 7, "missed": 2},
        "outside": 1, "night": 2, "temp": {"created": 2, "used": 1},
        "batteries": [{"lock": "1111", "pct": 61, "days": 80.4, "keypad_critical": True}, {"lock": "2222", "pct": None}],
    }
    title_fr, body_fr = weekly_text("fr", report, "Maison")
    title_en, body_en = weekly_text("en", report, "Maison")
    assert "Maison" in title_fr and "Maison" in title_en and title_fr != title_en
    assert "Infirmière" in body_fr and "Infirmière" in body_en and "61" in body_fr and "80" in body_fr
    assert "6" in body_fr and "2" in body_fr and body_fr != body_en
    _, empty = weekly_text("fr", {"total": 0}, "Maison")
    assert empty and "Infirmière" not in empty
    assert method_label("fr", "keypad_code") != method_label("fr", "inconnu-xyz") == method_label("fr", None)
    assert method_label("en", "fingerprint") and "{" not in body_en and "{" not in body_fr
