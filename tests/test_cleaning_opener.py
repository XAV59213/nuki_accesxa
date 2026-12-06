"""Ménage entre séjours (créneaux) et prise en charge de l'Opener (états, journal, profils)."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from custom_components.nuki_accesxa.activity import classify, find_arrivals, is_relevant
from custom_components.nuki_accesxa.cleaning import (
    TurnoverSettings, current_window, parse_settings, settings_to_dict, slots_between, turnover_windows,
)
from custom_components.nuki_accesxa.ical import Reservation
from custom_components.nuki_accesxa.nuki_map import OPENER_ACTION_CODES, lock_snapshot
from custom_components.nuki_accesxa.profiles import desired, expand, parse_profile, plan_profiles, status
from dataclasses import replace

TZ = ZoneInfo("Europe/Paris")
PREFIX = "NA-"


def res(uid, d1, h1, d2, h2):
    return Reservation(uid, datetime(2026, 12, d1, h1, 0, tzinfo=TZ), datetime(2026, 12, d2, h2, 0, tzinfo=TZ))


STAYS = [res("a", 1, 16, 4, 10), res("b", 4, 16, 8, 10), res("c", 12, 16, 15, 10)]


def test_turnover_until_next_arrival_with_delay():
    s = TurnoverSettings(enabled=True, profile_id="p", delay_min=30)
    w = turnover_windows(STAYS, s, TZ)
    assert w[0] == (datetime(2026, 12, 4, 10, 30, tzinfo=TZ), datetime(2026, 12, 4, 16, 0, tzinfo=TZ))
    # 8 → 12 décembre : plafonné à la durée maximale (12 h par défaut)
    assert w[1] == (datetime(2026, 12, 8, 10, 30, tzinfo=TZ), datetime(2026, 12, 8, 22, 30, tzinfo=TZ))
    assert len(w) == 2  # pas de séjour après « c » : ignoré


def test_turnover_latest_end_and_default_length():
    s = TurnoverSettings(enabled=True, profile_id="p", latest_end=time(14, 0), skip_if_no_next=False, default_hours=3)
    w = turnover_windows(STAYS, s, TZ)
    assert w[0][1] == datetime(2026, 12, 4, 14, 0, tzinfo=TZ)
    assert w[-1] == (datetime(2026, 12, 15, 10, 0, tzinfo=TZ), datetime(2026, 12, 15, 13, 0, tzinfo=TZ))
    # heure limite déjà passée le jour du départ : reportée au lendemain
    late = TurnoverSettings(enabled=True, profile_id="p", latest_end=time(9, 0), max_hours=48)
    assert turnover_windows(STAYS, late, TZ)[1][1] == datetime(2026, 12, 9, 9, 0, tzinfo=TZ)


def test_turnover_disabled_overlapping_and_current():
    assert turnover_windows(STAYS, TurnoverSettings(), TZ) == []
    overlap = [res("x", 1, 16, 5, 10), res("y", 3, 16, 6, 10)]  # chevauchement : pas de créneau négatif
    assert turnover_windows(overlap, TurnoverSettings(enabled=True, profile_id="p"), TZ) == []
    s = TurnoverSettings(enabled=True, profile_id="p")
    now = datetime(2026, 12, 5, 12, 0, tzinfo=TZ)
    assert current_window(STAYS, s, TZ, now)[0] == datetime(2026, 12, 8, 10, 0, tzinfo=TZ)


def test_settings_roundtrip_and_bounds():
    s = parse_settings({"enabled": True, "profile_id": "p", "delay_min": 9999, "latest_end": "14:30", "default_hours": 0})
    assert s.delay_min == 720 and s.latest_end == time(14, 30) and s.default_hours == 4
    assert parse_settings(settings_to_dict(s)) == s
    assert parse_settings({"latest_end": "n'importe"}).latest_end is None


def test_slots_between_split_by_day():
    w = [(datetime(2026, 12, 8, 20, 0, tzinfo=TZ), datetime(2026, 12, 9, 2, 0, tzinfo=TZ))]
    out = slots_between(w, datetime(2026, 12, 1, tzinfo=TZ), datetime(2026, 12, 31, tzinfo=TZ), TZ)
    assert out == [{"date": "2026-12-08", "from": "20:00", "until": "23:59", "turnover": True},
                   {"date": "2026-12-09", "from": "00:00", "until": "02:00", "turnover": True}]


def test_turnover_profile_creates_code_for_window():
    p = replace(parse_profile({"kind": "cleaning", "label": "Ménage", "weekdays": ["mon"], "time_from": "09:00",
                               "time_until": "12:00"}, profile_id="1a2b3c4d"), turnover=True)
    assert p.calendar_driven
    s = TurnoverSettings(enabled=True, profile_id=p.id, delay_min=15)
    now = datetime(2026, 12, 3, 12, 0, tzinfo=TZ)
    window = current_window(STAYS, s, TZ, now)
    slots = expand(p)
    plan = plan_profiles(now, slots, [], prefix=PREFIX, tz=TZ, soft_limit=190, known_keys={x.key for x in slots},
                         windows={p.id: window})
    assert len(plan.creates) == 1
    want = plan.creates[0].want
    assert want.name.startswith("NA-MEN-") and want.frm == window[0] and want.until == window[1]
    assert desired(p, PREFIX, TZ, window).weekdays == 127
    assert status(now, p, TZ, present=False, window=None) == "scheduled"


def test_profile_codes_removed_from_excluded_device():
    p = parse_profile({"kind": "cleaning", "label": "Ménage", "weekdays": ["mon"], "time_from": "09:00",
                       "time_until": "12:00"}, profile_id="1a2b3c4d")
    key = expand(p)[0].key
    auth = {"id": "b" * 24, "type": 13, "name": f"NA-MEN-{key}", "enabled": True}
    now = datetime(2026, 12, 7, 10, 0, tzinfo=TZ)
    # appareil exclu : slots=[] et clés du logement retirées des clés connues -> suppression
    plan = plan_profiles(now, [], [auth], prefix=PREFIX, tz=TZ, soft_limit=190, known_keys=set())
    assert [d.reason for d in plan.deletes] == ["orphan"]


def test_opener_snapshot():
    raw = {"smartlockId": 2, "type": 2, "name": "Portail", "state": {"mode": 3, "state": 3, "ringToOpenEnd": "2026-12-07T10:30:00.000Z",
                                                                    "batteryCritical": False}}
    snap = lock_snapshot(raw)
    assert snap["is_opener"] and snap["ring_to_open"] and snap["continuous_mode"]
    assert snap["battery_pct"] is None and snap["lock_state"] == "ring_to_open_active"
    lock = lock_snapshot({"smartlockId": 3, "type": 5, "state": {"mode": 2, "state": 1, "batteryCharge": 80}})
    assert lock["ring_to_open"] is None and lock["continuous_mode"] is None and lock["battery_pct"] == 80
    assert OPENER_ACTION_CODES == {"activate_rto": 1, "deactivate_rto": 2, "electric_strike": 3, "activate_cm": 6, "deactivate_cm": 7}


def _opener_entry(action, trigger=255, name=None, **olog):
    e = {"id": "o1", "date": "2026-12-07T09:00:00.000Z", "smartlockId": 2, "deviceType": 2,
         "action": action, "trigger": trigger, "state": 0, "openerLog": olog}
    if name:
        e["name"] = name
    return e


def test_opener_ring_and_actions_in_log():
    ring = classify(_opener_entry(224, flagDoorbellSuppression=True, source=0), {}, PREFIX)
    assert ring.category == "ring" and ring.action == "ring" and ring.ring_suppressed and ring.opener_source == "doorbell"
    assert is_relevant(ring)
    rto = classify(_opener_entry(1, source=2), {}, PREFIX)
    assert rto.category == "opener" and rto.action == "rto_activated" and rto.opener_source == "app"
    opened = classify(_opener_entry(3, trigger=255, name="NA-MEN-0a1b2c3d", source=6), {}, PREFIX)
    assert opened.action == "opener_open" and opened.profile_key == "0a1b2c3d"
    # une serrure garde ses libellés habituels
    lock = classify({"id": "l", "date": "2026-12-07T09:00:00.000Z", "smartlockId": 1, "deviceType": 5,
                     "action": 1, "trigger": 255, "state": 0}, {}, PREFIX)
    assert lock.category == "lock" and lock.action == "unlock" and lock.ring_suppressed is None


def test_opener_keypad_open_counts_as_arrival():
    from custom_components.nuki_accesxa.codes import managed_name, reservation_key
    from custom_components.nuki_accesxa.rotation import Settings
    stay = Reservation("u1", datetime(2026, 12, 7, 8, 0, tzinfo=TZ), datetime(2026, 12, 9, 10, 0, tzinfo=TZ))
    settings = Settings(property_id="maison")
    key = reservation_key("maison", "u1")
    ev = classify(_opener_entry(3, trigger=255, name=managed_name(PREFIX, key), source=6), {}, PREFIX)
    assert ev.reservation_key == key and ev.trigger == "keypad"
    found = find_arrivals([ev], [stay], settings, set())
    assert key in found
    assert timedelta(0) <= found[key] - stay.start <= timedelta(hours=2)
