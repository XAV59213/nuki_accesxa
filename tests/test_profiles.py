from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.nuki_accesxa.codes import managed_name, parse_managed, parse_managed_name
from custom_components.nuki_accesxa.profiles import (
    PROFILE_KINDS, ProfileError, desired, expand, load_profiles, member_key, new_profile_id,
    occurrences, parse_profile, plan_profiles, profile_to_dict, status,
)
from custom_components.nuki_accesxa.rotation import to_nuki_date

TZ = ZoneInfo("Europe/Paris")
NOW = datetime(2026, 12, 7, 10, 0, tzinfo=TZ)  # lundi
PREFIX = "NA-"


def prof(**kw):
    data = {"kind": "cleaning", "label": "Société Exemple", "weekdays": ["mon", "thu"], "time_from": "09:00", "time_until": "12:00"}
    data.update(kw)
    return parse_profile(data, profile_id=kw.get("id", "1a2b3c4d"))


def auth(name, **kw):
    a = {"id": "a" * 24, "type": 13, "name": name, "enabled": True, "allowedWeekDays": 127,
         "allowedFromTime": 0, "allowedUntilTime": 1439}
    a.update(kw)
    return a


def plan(slots, auths, **kw):
    keys = {s.key for s in slots}
    return plan_profiles(NOW, slots, auths, prefix=PREFIX, tz=TZ, soft_limit=190, known_keys=kw.pop("known", keys), **kw)


def test_kinds_exclude_guest():
    assert "guest" not in PROFILE_KINDS
    assert set(PROFILE_KINDS) == {"cleaning", "doctor", "nurse", "guardian", "friends", "family", "custom"}


def test_parse_defaults_and_roundtrip():
    p = prof()
    assert p.weekdays == ("mon", "thu") and (p.time_from, p.time_until) == (540, 720)
    assert p.enabled and p.notify and not p.notify_member
    again = parse_profile(profile_to_dict(p), profile_id=p.id)
    assert again == p
    assert load_profiles([profile_to_dict(p)]) == [p]


@pytest.mark.parametrize("bad", [
    {"kind": "inconnu"}, {"label": ""}, {"label": "x" * 41}, {"weekdays": []}, {"weekdays": ["lun"]},
    {"time_from": "12:00", "time_until": "09:00"}, {"time_from": "abc"},
    {"date_from": "2026-12-10", "date_to": "2026-12-01"}, {"members": ["person.alice"]},
])
def test_parse_rejects(bad):
    with pytest.raises(ProfileError):
        prof(**bad)


def test_members_only_for_family_and_valid_entities():
    p = prof(kind="family", members=["person.alice", "person.bob", "person.alice"])
    assert p.members == ("person.alice", "person.bob")
    with pytest.raises(ProfileError):
        prof(kind="family", members=["sensor.x"])


def test_expand_one_code_per_member():
    p = prof(kind="family", members=["person.alice", "person.bob"])
    slots = expand(p)
    assert [s.person for s in slots] == ["person.alice", "person.bob"]
    assert len({s.key for s in slots}) == 2 and all(len(s.key) == 8 for s in slots)
    assert slots[0].key == member_key(p.id, "person.alice")
    assert [s.key for s in expand(prof())] == ["1a2b3c4d"]
    assert len(new_profile_id()) == 8


def test_nuki_name_has_no_personal_data():
    p = prof(kind="family", label="Alice Dupont", members=["person.alice"])
    slot = expand(p)[0]
    name = desired(p, PREFIX, TZ, None, slot.key).name
    assert name.startswith("NA-FAM-") and "alice" not in name.lower() and "dupont" not in name.lower()
    assert parse_managed(PREFIX, name) == ("family", slot.key)
    assert parse_managed_name(PREFIX, name) is None  # jamais pris pour un code voyageur
    assert managed_name(PREFIX, "1a2b3c4d", "cleaning") == "NA-MEN-1a2b3c4d"


def test_status_values():
    assert status(NOW, prof(enabled=False), TZ, present=True) == "suspended"
    assert status(NOW, prof(), TZ, present=True) == "active"
    assert status(NOW, prof(), TZ, present=False) == "pending"
    assert status(NOW, prof(date_from="2026-12-20"), TZ, present=False) == "scheduled"
    assert status(NOW, prof(date_to="2026-12-01"), TZ, present=True) == "expired"


def test_plan_creates_code_with_schedule():
    p = prof()
    pl = plan(expand(p), [])
    assert len(pl.creates) == 1
    want = pl.creates[0].want
    assert want.name == "NA-MEN-1a2b3c4d" and want.weekdays == 64 + 8
    assert (want.time_from, want.time_until) == (540, 720) and want.frm is None and want.until is None


def test_plan_waits_for_start_date_then_creates():
    p = prof(date_from="2026-12-20")
    assert plan(expand(p), []).creates == []
    p2 = prof(date_from="2026-12-08")  # J-1 : dans la fenêtre de création (2 jours)
    pl = plan(expand(p2), [])
    assert len(pl.creates) == 1 and pl.creates[0].want.frm.date() == date(2026, 12, 8)


def test_plan_updates_schedule():
    p = prof(weekdays=["tue"], time_from="10:00", time_until="11:00")
    a = auth("NA-MEN-1a2b3c4d", allowedWeekDays=72, allowedFromTime=540, allowedUntilTime=720)
    pl = plan(expand(p), [a])
    assert not pl.creates and not pl.deletes
    assert pl.updates[0].payload == {"allowedWeekDays": 32, "allowedFromTime": 600, "allowedUntilTime": 660}


def test_suspend_keeps_code_and_resume():
    p = prof(enabled=False)
    a = auth("NA-MEN-1a2b3c4d", allowedWeekDays=72, allowedFromTime=540, allowedUntilTime=720)
    pl = plan(expand(p), [a])
    assert pl.updates[0].payload == {"enabled": False} and not pl.deletes and not pl.creates
    # suspendu sans code : rien n'est créé
    assert plan(expand(p), []).creates == []
    # reprise : même code réactivé
    paused = {**a, "enabled": False}
    pl2 = plan(expand(prof()), [paused])
    assert pl2.updates and pl2.updates[0].payload == {"enabled": True} and not pl2.creates


def test_expired_and_orphan_deleted_guest_untouched():
    p = prof(date_to="2026-12-01")
    a = auth("NA-MEN-1a2b3c4d", allowedWeekDays=72, allowedFromTime=540, allowedUntilTime=720)
    orphan = auth("NA-MED-ffffffff", id="b" * 24)
    guest = auth("NA-VOY-deadbeef", id="c" * 24)
    legacy = auth("NA-deadbeef", id="d" * 24)
    foreign = auth("Code de la famille", id="e" * 24)
    pl = plan(expand(p), [a, orphan, guest, legacy, foreign])
    reasons = {d.auth_id: d.reason for d in pl.deletes}
    assert reasons == {"a" * 24: "expired", "b" * 24: "orphan"}


def test_removing_date_bounds_rebuilds_code():
    p = prof()
    dated = auth("NA-MEN-1a2b3c4d", allowedWeekDays=72, allowedFromTime=540, allowedUntilTime=720,
                 allowedUntilDate=to_nuki_date(NOW + timedelta(days=5)))
    pl = plan(expand(p), [dated])
    assert [d.reason for d in pl.deletes] == ["rebuild"]


def test_duplicates_are_removed():
    p = prof()
    a1 = auth("NA-MEN-1a2b3c4d", allowedWeekDays=72, allowedFromTime=540, allowedUntilTime=720)
    a2 = {**a1, "id": "f" * 24}
    pl = plan(expand(p), [a1, a2])
    assert [d.reason for d in pl.deletes] == ["duplicate"]


def test_soft_limit_blocks_creation():
    p = prof()
    fillers = [auth(f"Autre {i}", id=f"{i:024x}") for i in range(190)]
    pl = plan(expand(p), fillers)
    assert pl.creates == [] and pl.blocked == ["1a2b3c4d"]


def test_calendar_driven_uses_window():
    p = prof(calendar_entity="calendar.menage")
    start, end = NOW + timedelta(hours=3), NOW + timedelta(hours=6)
    pl = plan(expand(p), [], windows={p.id: (start, end)})
    w = pl.creates[0].want
    assert w.weekdays == 127 and (w.time_from, w.time_until) == (0, 1439) and w.frm == start and w.until == end
    # sans fenêtre : rien n'est créé et un code existant est retiré
    assert plan(expand(p), [], windows={p.id: None}).creates == []
    a = auth("NA-MEN-1a2b3c4d")
    assert [d.reason for d in plan(expand(p), [a], windows={p.id: None}).deletes] == ["no_window"]


def test_family_members_each_get_a_code():
    p = prof(kind="family", members=["person.alice", "person.bob"])
    pl = plan(expand(p), [])
    assert len(pl.creates) == 2
    assert {c.person for c in pl.creates} == {"person.alice", "person.bob"}
    assert all(c.want.name.startswith("NA-FAM-") for c in pl.creates)


def test_occurrences_follow_weekdays_and_dates():
    p = prof(date_from="2026-12-10")
    occ = occurrences(p, date(2026, 12, 7), date(2026, 12, 21))
    assert [o["date"] for o in occ] == ["2026-12-10", "2026-12-14", "2026-12-17"]
    assert occ[0]["from"] == "09:00" and occ[0]["until"] == "12:00"
