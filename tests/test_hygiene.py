"""Serrures partagées entre logements, entités orphelines, réparation du calendrier (logique pure)."""

import pytest

from custom_components.nuki_accesxa.hygiene import apply_calendar_fix, shared_locks, stale_unique_ids

PROPS = [
    {"id": "maison", "name": "Maison", "smartlock_ids": ["111", 222]},
    {"id": "gite", "name": "Gîte", "smartlock_ids": ["333"]},
]


def test_shared_locks_detects_other_properties():
    assert shared_locks(PROPS, ["222", "999"]) == {"222": ["Maison"]}
    assert shared_locks(PROPS, [333]) == {"333": ["Gîte"]}
    assert shared_locks(PROPS, ["444"]) == {}


def test_shared_locks_ignores_the_edited_property():
    assert shared_locks(PROPS, ["111"], exclude_id="maison") == {}
    assert shared_locks(PROPS, ["111", "333"], exclude_id="maison") == {"333": ["Gîte"]}


def test_stale_unique_ids():
    ids = [
        "maison_occupancy", "maison_calendar", "maison_occupied", "maison_next_arrival", "maison_current_stay",
        "maison_111_keypad_codes", "maison_profile_0a1b2c3d_status", "maison_profile_0a1b2c3d_enabled",
        "ancien_occupancy", "ancien_profile_0a1b2c3d_status", "ancien_111_keypad_codes", "mon_gite_actual_arrival",
        "lock_111_battery", "lock_111_opener_continuous", "lock_999_battery", "lock_999_imported_ab12",
        "01HZZZZZZZZZZZZZZZZZZZZZZZ_account", "01HZZZZZZZZZZZZZZZZZZZZZZZ_webhook_status",
    ]
    stale = stale_unique_ids(ids, {"maison", "gite"}, {"111", "222"})
    assert set(stale) == {
        "ancien_occupancy", "ancien_profile_0a1b2c3d_status", "ancien_111_keypad_codes", "mon_gite_actual_arrival",
        "lock_999_battery", "lock_999_imported_ab12",
    }


def test_stale_never_touches_entry_level_or_unknown_patterns():
    assert stale_unique_ids(["abc_account", "abc_webhook_status", "autre", ""], set(), set()) == []


def test_apply_calendar_fix_replaces_sources_only():
    props = [{"id": "gite", "name": "Gîte", "calendar_entities": ["calendar.old"], "ical_urls": ["http://x"], "profiles": [1]}]
    out = apply_calendar_fix(props, "gite", ["calendar.new"], [" "])
    assert out[0]["calendar_entities"] == ["calendar.new"] and out[0]["ical_urls"] == []
    assert out[0]["profiles"] == [1] and props[0]["calendar_entities"] == ["calendar.old"]  # l'original est intact
    out = apply_calendar_fix(props, "gite", [], ["https://example.org/a.ics"])
    assert out[0]["ical_urls"] == ["https://example.org/a.ics"]


def test_apply_calendar_fix_validates():
    with pytest.raises(ValueError, match="no_source"):
        apply_calendar_fix(PROPS, "maison", [], [])
    with pytest.raises(ValueError, match="unknown_property"):
        apply_calendar_fix(PROPS, "inconnu", ["calendar.x"], [])
