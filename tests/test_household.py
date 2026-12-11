"""Maison principale : logique pure (groupes, présence, visites, manquées, hors créneau) et séparation avec les locations. Données fictives."""

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from custom_components.nuki_accesxa.household import (
    GROUP_ORDER, Sched, build_entry, family_summary, group_entries, group_of, is_outside, merge_visits,
    person_home, person_transition, sched_from_dict, slots_on, visit_counts,
)

PKG = Path(__file__).resolve().parent.parent / "custom_components" / "nuki_accesxa"
ROOT = PKG.parent.parent
UTC = timezone.utc
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)  # lundi
RENTAL_WORDS = re.compile(r"s[ée]jour|voyageur|r[ée]serv|check-?in|guest|\bstay|occup|booking|prochaine arriv|next arriv|arriv[ée]e r[ée]elle|actual arrival"
                          r"|aufenthalt|\bgast|reservier|anreise|belegt|soggiorno|ospit|prenot|occupat|arrivo (?:previsto|effettivo)"
                          r"|verblijf|\bgast|gereserv|bezett|aankomst (?:gepland|werkelijk)", re.I)


def entry(kind="nurse", sched=None, times=(), person=None, state=None, status="active", enabled=True, now=NOW, **extra):
    return build_entry(entry_id=f"{kind}-x", source="profile", kind=kind, label=kind, person=person, person_name=None,
                       person_state=state, enabled=enabled, status=status, sched=sched, times=list(times), now=now, tz=UTC, extra=extra or None)


def test_groups_follow_the_kinds_and_hide_the_empty_ones():
    assert [group_of(k) for k in ("family", "doctor", "nurse", "friends", "cleaning", "guardian", "custom", None)] == \
        ["family", "carers", "carers", "friends", "services", "services", "other", "other"]
    rows = group_entries([entry("nurse"), entry("doctor"), entry("friends")])
    assert [g["id"] for g in rows] == ["carers", "friends"] and rows[0]["total"] == 2
    assert group_entries([]) == [] and GROUP_ORDER[0] == "family"


def test_schedule_and_outside_of_slot():
    s = sched_from_dict({"weekdays": ["mon", "wed"], "time_from": "08:00", "time_until": "13:00"})
    assert slots_on(s, date(2026, 12, 7)) == [(480, 780)] and slots_on(s, date(2026, 12, 8)) == []
    assert not is_outside(s, datetime(2026, 12, 7, 9, 0, tzinfo=UTC), UTC)
    assert is_outside(s, datetime(2026, 12, 7, 15, 0, tzinfo=UTC), UTC)
    assert is_outside(s, datetime(2026, 12, 8, 9, 0, tzinfo=UTC), UTC)  # mardi : jour non prévu
    assert not is_outside(s, datetime(2026, 12, 7, 13, 3, tzinfo=UTC), UTC)  # tolérance de 5 min
    assert not is_outside(None, NOW, UTC)  # accès sans restriction


def test_visits_are_merged_and_counted():
    t0 = datetime(2026, 12, 7, 9, 0, tzinfo=UTC)
    assert len(merge_visits([t0, t0 + timedelta(minutes=3), t0 + timedelta(hours=2)])) == 2
    assert visit_counts([t0, t0 + timedelta(days=-3)], NOW, UTC) == (1, 2)


def test_family_presence_comes_from_the_person_entity():
    home = entry("family", person="person.demo", state="home")
    away = entry("family", person="person.demo", state="not_home")
    assert home["presence"] == "person" and home["present"] is True and away["present"] is False
    unknown = entry("family", person="person.demo", state="unknown", times=[NOW - timedelta(minutes=20)])
    assert unknown["presence"] == "log" and unknown["present"] is True  # repli : estimation d'après le journal
    assert person_home("home") is True and person_home("work") is False and person_home("unavailable") is None
    assert family_summary([{"name": "A", "home": True}, {"name": "B", "home": False}]) == {
        "persons": [{"name": "A", "home": True}, {"name": "B", "home": False}], "count": 1, "names": ["A"], "someone_home": True}
    assert family_summary([{"name": "A", "home": None}])["someone_home"] is None
    assert person_transition("not_home", "home") == "arrived" and person_transition("home", "not_home") == "left"
    assert person_transition(None, "home") is None and person_transition("home", "home") is None


def test_visitor_presence_is_an_estimate_bounded_by_the_slot():
    s = Sched(("mon",), 660, 780)
    soon = entry("nurse", s, [datetime(2026, 12, 7, 11, 50, tzinfo=UTC)])
    old = entry("nurse", s, [datetime(2026, 12, 7, 9, 0, tzinfo=UTC)])
    assert soon["presence"] == "log" and soon["present"] is True and old["present"] is False


def test_missed_visit_only_for_expected_kinds_with_a_finished_slot():
    s = Sched(("mon",), 480, 600)
    assert entry("nurse", s)["missed"] is True
    assert entry("nurse", s, [datetime(2026, 12, 7, 9, 2, tzinfo=UTC)])["missed"] is False
    assert entry("nurse", s, now=datetime(2026, 12, 7, 9, 0, tzinfo=UTC))["missed"] is False  # créneau en cours
    assert entry("friends", s)["missed"] is False  # une visite d'amis n'est pas « attendue »
    assert entry("nurse", s, enabled=False, status="deleted")["missed"] is False
    assert entry("nurse", Sched(("tue",), 480, 600))["missed"] is False  # pas de créneau aujourd'hui


def test_extra_fields_are_carried_but_never_a_code():
    e = entry("doctor", auth_id="a" * 24, has_code=True, adopted=True)
    assert e["auth_id"] == "a" * 24 and e["has_code"] is True and e["adopted"] is True
    assert not re.search(r"\b\d{6}\b", json.dumps(e))


def test_primary_view_has_no_rental_vocabulary():
    """Les textes de la vue « maison principale » (cartes, notifications, blueprints) n'emploient pas le vocabulaire des locations."""
    for name, pat in (("nuki-accesxa-card.js", r"hh: \{.*?\n    \},"), ("nuki-accesxa-overview-card.js", r"hh: \{[^\n]*\},"), ("nuki-accesxa-calendar-card.js", r"plan: \{[^\n]*\},")):
        text = (PKG / "frontend" / name).read_text(encoding="utf-8")
        blocks = re.findall(pat, text, re.S)
        assert len(blocks) == 5, (name, len(blocks))  # fr + en + de + it + nl
        for b in blocks:
            assert not RENTAL_WORDS.search(b), (name, RENTAL_WORDS.search(b).group(0))
    for bp in ("family_presence", "household_alert", "profile_expiry_reminder", "child_return", "auto_lock"):
        raw = (ROOT / "blueprints" / "automation" / "nuki_accesxa" / f"{bp}.yaml").read_text(encoding="utf-8")
        assert "Maison principale / Primary home" in raw and not RENTAL_WORDS.search(raw.split("input:")[0].split("name:")[1]), bp


def test_blueprints_are_tagged_by_type():
    tags = {"[🏠 Maison principale / Primary home]": 0, "[🧳 Location / Rental]": 0, "[🔑 Tous types / All types]": 0}
    for f in sorted((ROOT / "blueprints" / "automation" / "nuki_accesxa").glob("*.yaml")):
        name = next(ln for ln in f.read_text(encoding="utf-8").splitlines() if ln.startswith("  name:"))
        found = [t for t in tags if t in name]
        assert len(found) == 1, f.name
        tags[found[0]] += 1
    assert all(tags.values()), tags


def test_cards_distinguish_primary_home_from_rental():
    card = (PKG / "frontend" / "nuki-accesxa-card.js").read_text(encoding="utf-8")
    assert "mdi:home-heart" in card and "mdi:bag-suitcase" in card and "badge_primary" in card and "badge_rental" in card
    ov = (PKG / "frontend" / "nuki-accesxa-overview-card.js").read_text(encoding="utf-8")
    assert "sec_primary" in ov and "sec_rental" in ov and "mdi:home-heart" in ov and "mdi:bag-suitcase" in ov
    cal = (PKG / "frontend" / "nuki-accesxa-calendar-card.js").read_text(encoding="utf-8")
    assert "nuki_accesxa/access_plan" in cal and "_isPlan" in cal and '"month"' in cal and '"week"' in cal
    # Maison principale : ni séjour courant, ni calendrier de séjours dans la carte principale
    assert 'prop.residence_type !== "primary"' in card and "const household = prop && prop.residence_type" in card


def test_adopted_profiles_are_rendered_in_the_household_groups_not_the_to_adopt_list():
    card = (PKG / "frontend" / "nuki-accesxa-card.js").read_text(encoding="utf-8")
    assert "const here = new Set(" in card and "r.adopted && here.has(r.auth_id)" in card
    assert "_adoptDialog(t, prop" in card and "<details class=\"hdet\"><summary>${t.hh.pending}" in card
