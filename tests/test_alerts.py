"""Alertes : codes refusés (fenêtre / seuil) et nouvelles autorisations non gérées. Aucune donnée réelle."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from custom_components.nuki_accesxa.alerts import (
    attempt_record, count_in_window, crossed_threshold, invalid_method, last_method,
    merge_attempts, new_unmanaged_auths, unmanaged_event_payload,
)
from custom_components.nuki_accesxa.activity import classify

PREFIX = "NA-"
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def ev(state="invalid_code", minutes=0, i="a"):
    return SimpleNamespace(
        state=state, date=NOW - timedelta(minutes=minutes),
        log_id=i, action="unlock", trigger="keypad_error", success=False,
    )


def test_invalid_method_from_swagger_states():
    assert invalid_method(ev("invalid_code")) == "code"
    assert invalid_method(ev("invalid_fingerprint")) == "fingerprint"
    assert invalid_method(ev("invalid_nfc_tag")) == "nfc"
    assert invalid_method(ev("success")) is None
    assert invalid_method({"state": 224}) == "code"
    assert invalid_method({"state": 225}) == "fingerprint"
    assert invalid_method({"state": 226}) == "nfc"
    assert invalid_method({"state": 0}) is None


def test_classify_then_invalid_method():
    raw = {"id": "x", "date": "2026-12-06T12:00:00.000Z", "action": 1, "trigger": 253, "state": 224}
    event = classify(raw, {}, PREFIX)
    assert event is not None and invalid_method(event) == "code" and event.success is False
    fp = classify({**raw, "state": 225}, {}, PREFIX)
    assert invalid_method(fp) == "fingerprint"


def test_window_count_and_threshold_crossing():
    first = [ev(minutes=8, i="1"), ev(minutes=5, i="2")]
    merged = merge_attempts([], first, NOW)
    n, methods = count_in_window(merged, NOW, timedelta(minutes=10))
    assert n == 2 and methods["code"] == 2
    later = merge_attempts(merged, [ev(minutes=0, i="3")], NOW)
    n2, _ = count_in_window(later, NOW, timedelta(minutes=10))
    assert n2 == 3 and crossed_threshold(n, n2, 3)
    assert not crossed_threshold(n2, n2 + 0, 3)  # déjà au-dessus : pas de re-franchissement
    # hors fenêtre
    old = merge_attempts([], [ev(minutes=15, i="old")], NOW)
    assert count_in_window(old, NOW, timedelta(minutes=10))[0] == 0
    # déduplication
    dup = merge_attempts(merged, first, NOW)
    assert count_in_window(dup, NOW, timedelta(minutes=10))[0] == 2
    assert last_method([ev("invalid_fingerprint", minutes=0), ev("invalid_code", minutes=1)]) == "code"


def test_attempt_record_has_no_code_or_name():
    rec = attempt_record(ev())
    assert set(rec) == {"date", "ts", "method"} and rec["method"] == "code"
    assert "name" not in rec


def test_new_unmanaged_skips_first_seed_and_managed():
    auths = [
        {"id": "a" * 24, "type": 0, "name": "Compte fictif", "enabled": True},
        {"id": "b" * 24, "type": 13, "name": "NA-MEN-0a1b2c3d", "enabled": True, "code": 123456},
    ]
    fresh, known, first = new_unmanaged_auths(None, auths, PREFIX)
    assert first and fresh == [] and set(known) == {"a" * 24, "b" * 24}
    # rien de nouveau
    assert new_unmanaged_auths(known, auths, PREFIX) == ([], known, False)
    # nouveau code géré : pas d'alerte
    managed = auths + [{"id": "c" * 24, "type": 13, "name": "NA-VOY-0a1b2c3d", "code": 234567}]
    fresh, known2, first = new_unmanaged_auths(known, managed, PREFIX)
    assert not first and fresh == [] and "c" * 24 in known2
    # nouvelle autorisation existante
    outsider = managed + [{"id": "d" * 24, "type": 13, "name": "Code voisin fictif", "code": 345678}]
    fresh, known3, _ = new_unmanaged_auths(known2, outsider, PREFIX)
    assert len(fresh) == 1 and fresh[0]["id"] == "d" * 24
    payload = unmanaged_event_payload(fresh[0], show_name=True)
    assert payload["category"] == "keypad_code" and payload["name"] == "Code voisin fictif"
    assert "code" not in payload and "345678" not in repr(payload)
    hidden = unmanaged_event_payload(fresh[0], show_name=False)
    assert "name" not in hidden
    # suppression : l'id disparaît de la liste connue, pas d'alerte
    remaining = [a for a in outsider if a["id"] != "a" * 24]
    fresh, known4, _ = new_unmanaged_auths(known3, remaining, PREFIX)
    assert fresh == [] and "a" * 24 not in known4


def test_events_and_blueprint_names():
    from custom_components.nuki_accesxa.const import EVENT_INVALID_CODE, EVENT_UNMANAGED_AUTH
    assert EVENT_INVALID_CODE == "nuki_accesxa_invalid_code"
    assert EVENT_UNMANAGED_AUTH == "nuki_accesxa_unmanaged_auth_created"
