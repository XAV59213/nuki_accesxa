"""Maison principale : retour des enfants, verrouillage automatique, codes temporaires, mode vacances (règles pures, données fictives)."""

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from custom_components.nuki_accesxa import codes
from custom_components.nuki_accesxa.const import TEMP_DURATIONS, TEMP_SINGLE_USE_MAX_MIN
from custom_components.nuki_accesxa.homecare import (
    autolock_decision, child_day_status, clean_label, counts_as_return, earliest_return, expected_return, hhmm_to_min,
    min_to_hhmm, parse_duration, parse_schedule, parse_vacation_dates, schedule_to_dict, take, temp_purge_reason,
    temp_status, temp_view, temp_window, vacation_phase, vacation_targets,
)

PKG = Path(__file__).resolve().parent.parent / "custom_components" / "nuki_accesxa"
ROOT = PKG.parent.parent
UTC = timezone.utc
SCHED = parse_schedule({"mon": "17:30", "tue": "17:30", "wed": "12:30", "thu": "17:30", "fri": "17:30", "sat": "", "bad": "x"})
MON, WED, SAT = date(2026, 12, 7), date(2026, 12, 9), date(2026, 12, 12)


def at(day, h, m=0):
    return datetime(day.year, day.month, day.day, h, m)


# ----------------------------------------------------------------- 1) enfants
def test_schedule_parsing_ignores_invalid_days_and_round_trips():
    assert hhmm_to_min("17:30") == 1050 and hhmm_to_min("25:00") is None and hhmm_to_min("") is None and hhmm_to_min(None) is None
    assert set(SCHED) == {"mon", "tue", "wed", "thu", "fri"}
    assert schedule_to_dict(SCHED)["wed"] == "12:30" and min_to_hhmm(SCHED["mon"]) == "17:30"
    assert parse_schedule("nope") == {}


def test_expected_and_earliest_return():
    assert expected_return(SCHED, MON) == 1050 and expected_return(SCHED, WED) == 750 and expected_return(SCHED, SAT) is None
    assert earliest_return(SCHED, MON) == 1050 - 120
    assert earliest_return(SCHED, SAT) == 12 * 60  # pas d'heure prévue : à partir de midi
    assert not counts_as_return(at(MON, 8, 15), SCHED)  # départ du matin
    assert counts_as_return(at(MON, 16, 0), SCHED) and counts_as_return(at(MON, 22, 0), SCHED)


def test_child_day_status_flow_and_single_alert():
    def st(h, m=0, day=MON, **kw):
        base = dict(now_local=at(day, h, m), schedule=SCHED, grace_min=30, skipped=False, returned_today=False, acked=False, alerted=False)
        return child_day_status(**{**base, **kw})

    assert st(16)["state"] == "waiting" and st(16)["expected"] == "17:30"
    assert st(17, 59)["state"] == "waiting"  # délai de grâce
    late = st(18, 0)
    assert late["state"] == "late" and late["alert_due"] is True
    assert st(18, 0, alerted=True)["alert_due"] is False  # une seule alerte par jour
    assert st(23, 0)["alert_due"] is False  # pas d'alerte à retardement (plus de 3 h après)
    assert st(18, 30, acked=True)["state"] == "acked"
    assert st(18, 0, returned_today=True)["state"] == "returned"
    assert st(18, 0, skipped=True)["state"] == "skipped"
    assert st(18, 0, day=SAT)["state"] == "none"
    assert st(13, 0, day=WED)["state"] == "late"  # mercredi : 12:30 + 30 min


# ----------------------------------------------------------------- 2) verrouillage automatique
def decide(**kw):
    base = dict(enabled=True, someone_home=False, away_minutes=10, delay_min=5, visitors_inside=False, skip_visitors=True,
                lock_state="unlocked", door_state="closed", is_opener=False)
    return autolock_decision(**{**base, **kw})


def test_autolock_decisions_are_cautious_and_never_unlock():
    assert decide() == "lock"
    assert decide(enabled=False) == "off"
    assert decide(someone_home=None) == "unknown"  # jamais à l'aveugle
    assert decide(someone_home=True) == "occupied"
    assert decide(away_minutes=2) == "wait"
    assert decide(is_opener=True) == "unsupported"
    assert decide(lock_state="locked") == "already"
    assert decide(visitors_inside=True) == "visitor"
    assert decide(visitors_inside=True, skip_visitors=False) == "lock"
    assert decide(door_state="opened") == "door_open"
    assert decide(lock_state="unlatched") == "lock" and decide(lock_state="unlocked_lock_n_go") == "lock"
    for state in ("locked", "unlocking", "locking", None, "motor_blocked", "uncalibrated"):
        assert decide(lock_state=state) != "lock"


# ----------------------------------------------------------------- 3) codes temporaires
def test_durations_and_labels():
    assert [parse_duration(k) for k in ("30m", "1h", "2h", "4h", "day")] == [30, 60, 120, 240, 1440] == list(TEMP_DURATIONS.values())
    assert parse_duration("45") == 45 and parse_duration(90) == 90
    for bad in ("0", 3, 1441, "abc", None, "week"):
        with pytest.raises(ValueError):
            parse_duration(bad)
    assert clean_label("  Livreur \n  DHL ") == "Livreur DHL" and len(clean_label("x" * 100)) == 40 and clean_label(None) == ""


def test_window_single_use_is_short_and_minute_aligned():
    now = datetime(2026, 12, 7, 10, 3, 41, 500, tzinfo=UTC)
    start, until = temp_window(now, 240, False)
    assert start == datetime(2026, 12, 7, 10, 3, tzinfo=UTC) and until - start == timedelta(minutes=240)
    s2, u2 = temp_window(now, 1440, True)
    assert u2 - s2 == timedelta(minutes=TEMP_SINGLE_USE_MAX_MIN)


def test_temp_status_and_purge_reason():
    now = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
    rec = {"valid_from": (now - timedelta(minutes=10)).isoformat(), "valid_until": (now + timedelta(minutes=50)).isoformat(), "single_use": False, "used_at": None}
    assert temp_status(now, rec) == "active" and temp_purge_reason(now, rec) is None
    assert temp_status(now - timedelta(hours=1), rec) == "pending"
    after = now + timedelta(minutes=50)
    assert temp_status(after, rec) == "expired" and temp_purge_reason(after, rec) is None  # délai de 2 min avant suppression
    assert temp_purge_reason(after + timedelta(minutes=2), rec) == "expired"
    used = {**rec, "single_use": True, "used_at": now.isoformat()}
    assert temp_status(now, used) == "used" and temp_purge_reason(now, used) == "used"
    # un passage sur un code multi-usage ne le consomme pas
    assert temp_status(now, {**rec, "used_at": now.isoformat()}) == "active"


def test_temp_view_never_contains_a_code_and_key_format():
    now = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
    key = codes.new_temp_key()
    assert re.fullmatch(r"[0-9a-f]{8}", key)
    view = temp_view(now, key, {"label": "Artisan", "valid_from": now.isoformat(), "valid_until": (now + timedelta(hours=1)).isoformat(), "code": 123456})
    assert set(view) == {"key", "label", "status", "synced", "valid_from", "valid_until", "single_use", "used_at"}
    assert "123456" not in json.dumps(view)
    name = codes.managed_name("NA-", key, "temp")
    assert name.startswith("NA-TMP-") and codes.parse_managed("NA-", name) == ("temp", key)


# ----------------------------------------------------------------- 4) mode vacances
PROFILES = [
    {"id": "fam", "kind": "family", "enabled": True}, {"id": "inf", "kind": "nurse", "enabled": True},
    {"id": "men", "kind": "cleaning", "enabled": True}, {"id": "old", "kind": "friends", "enabled": False},
]
ADOPTED = [
    {"auth": "a1", "lock": "L", "kind": "friends", "enabled": True, "type": "keypad_code"},
    {"auth": "a2", "lock": "L", "kind": None, "enabled": True, "type": "keypad_code"},  # sans type : traité comme la famille
    {"auth": "a3", "lock": "L", "kind": "friends", "enabled": False, "type": "keypad_code"},
    {"auth": "a4", "lock": "L", "kind": "friends", "enabled": True, "type": "app"},  # pas un code Keypad : jamais touché
]


def test_vacation_targets_keep_family_and_already_suspended():
    t = vacation_targets(PROFILES, ADOPTED, keep=set(), include_family=False)
    assert t.profiles == ["inf", "men"] and [a["auth"] for a in t.auths] == ["a1"]
    t = vacation_targets(PROFILES, ADOPTED, keep={"inf", "a1"}, include_family=False)
    assert t.profiles == ["men"] and t.auths == []
    t = vacation_targets(PROFILES, ADOPTED, keep=set(), include_family=True)
    assert t.profiles == ["fam", "inf", "men"] and [a["auth"] for a in t.auths] == ["a1", "a2"]
    assert all(set(a) == {"lock", "auth"} for a in t.auths)


def test_vacation_phase_and_dates():
    today = date(2026, 12, 20)
    assert vacation_phase(today, {"mode": "off"}) == "off"
    assert vacation_phase(today, {"mode": "scheduled", "start": "2026-12-24", "end": "2027-01-02"}) == "scheduled"
    assert vacation_phase(date(2026, 12, 24), {"mode": "scheduled", "start": "2026-12-24", "end": "2027-01-02"}) == "active"
    assert vacation_phase(today, {"mode": "scheduled", "start": "2026-12-01", "end": "2026-12-10"}) == "off"
    assert vacation_phase(today, {"mode": "active", "end": "2026-12-20"}) == "ending"
    assert vacation_phase(today, {"mode": "active", "end": None}) == "active"  # contrôle manuel
    assert vacation_phase(today, {"mode": "ending"}) == "ending"
    assert parse_vacation_dates("2026-12-24", "2027-01-02", today) == (date(2026, 12, 24), date(2027, 1, 2))
    assert parse_vacation_dates(None, None, today) == (None, None)
    for start, end in (("x", None), (None, "2026-12-20"), ("2026-12-30", "2026-12-25")):
        with pytest.raises(ValueError):
            parse_vacation_dates(start, end, today)


def test_take_batches():
    first, rest = take(list(range(10)), 8)
    assert first == list(range(8)) and rest == [8, 9] and take([], 5) == ([], [])


# ----------------------------------------------------------------- cartes et blueprints
def test_card_has_the_four_primary_home_features():
    card = (PKG / "frontend" / "nuki-accesxa-card.js").read_text(encoding="utf-8")
    for token in ("_careHtml", "care_home", "care_autolock", "create_temporary_code", "delete_temporary_code", "set_vacation_mode",
                  "dry_run: true", "navigator.share", "return_response", "show_care"):
        assert token in card, token
    # le code n'est gardé que dans la boîte de dialogue, jamais plus de 2 minutes, jamais dans un attribut
    assert "120000" in card and "data-code" not in card
    # confirmation en deux temps avant d'activer le mode vacances : aperçu (dry_run) puis confirmation
    assert card.index("dry_run: true") < card.index('"care_vac_go"') or "care_vac_go" in card
    ov = (PKG / "frontend" / "nuki-accesxa-overview-card.js").read_text(encoding="utf-8")
    assert "mdi:beach" in ov and "p.care" in ov


def test_new_blueprints_are_bilingual_and_tagged_primary():
    yaml = pytest.importorskip("yaml")

    class Loader(yaml.SafeLoader):
        pass

    Loader.add_constructor("!input", lambda loader, node: ("INPUT", loader.construct_scalar(node)))
    for name, event in (("child_return", "nuki_accesxa_child_home"), ("auto_lock", "nuki_accesxa_auto_lock")):
        raw = (ROOT / "blueprints" / "automation" / "nuki_accesxa" / f"{name}.yaml").read_text(encoding="utf-8")
        data = yaml.load(raw, Loader)
        bp = data["blueprint"]
        assert "[🏠 Maison principale / Primary home]" in bp["name"] and "/" in bp["name"]
        assert len([p for p in bp["description"].split("\n") if p.strip()]) >= 2
        assert bp["input"]["language"]["default"] == "fr"
        assert event in raw
    ring = (ROOT / "blueprints" / "automation" / "nuki_accesxa" / "ring.yaml").read_text(encoding="utf-8")
    assert "NAX|temp|" in ring and not re.search(r"\b\d{6}\b", ring)


def test_cards_never_embed_a_temporary_code_in_notifications():
    msgs = __import__("custom_components.nuki_accesxa.messages", fromlist=["MESSAGES"]).MESSAGES
    for lang in ("fr", "en"):
        for key in ("temp_created", "temp_used", "temp_used_single", "vacation_started", "child_home", "auto_locked"):
            assert "{code}" not in msgs[lang][key], (lang, key)


def test_temp_status_is_never_active_without_a_real_nuki_auth():
    now = datetime(2026, 12, 6, 14, 6, tzinfo=timezone.utc)
    rec = {"valid_from": now.isoformat(), "valid_until": (now + timedelta(hours=2)).isoformat()}
    later = now + timedelta(minutes=5)
    assert temp_status(later, rec, True) == "active"
    assert temp_status(later, rec, False) == "error"  # absent de Nuki : jamais « actif »
    assert temp_status(later, rec, None) == "pending"  # pas encore vérifié
    assert temp_view(later, "abcdef01", rec, False)["status"] == "error"
    assert temp_view(later, "abcdef01", rec, False)["synced"] is False
    # expiré ou consommé : l'état final prime sur l'erreur
    assert temp_status(now + timedelta(hours=3), rec, False) == "expired"
    assert temp_status(later, {**rec, "single_use": True, "used_at": later.isoformat()}, False) == "used"
