"""Profils importés : les autorisations déjà chez Nuki (codes + empreintes, appli, Fob, badges) deviennent des profils.

Données fictives, de la forme observée sur un vrai compte (type 13 avec ``fingerprints``) ; aucun nom réel.
"""

import json
import pathlib
from datetime import timedelta

import pytest

from custom_components.nuki_accesxa.authz import AuthzError, summarize_auths
from custom_components.nuki_accesxa.imported import (
    auth_id_of, build_imported, drop_protected, imported_id, imported_uses, is_duplicate, is_imported_id,
    normalize_adoption, protected_ids,
)
from custom_components.nuki_accesxa.profiles import PROFILE_KINDS
from custom_components.nuki_accesxa.rotation import Settings, build_plan, to_nuki_date
from tests.test_authorizations import NOW, PREFIX, make_auths

PKG = pathlib.Path(__file__).resolve().parent.parent / "custom_components" / "nuki_accesxa"


def rows(show_names=True, adoptions=None, stats=None):
    items = summarize_auths(make_auths(), PREFIX, show_names=show_names, now=NOW)["items"]
    return build_imported({"111": items}, adoptions or {}, stats=stats)


def test_every_existing_auth_becomes_a_profile_and_managed_ones_do_not():
    r = rows()
    assert len(r) == 15  # 16 autorisations - 1 code géré
    cats = {}
    for x in r:
        cats[x["category"]] = cats.get(x["category"], 0) + 1
    assert cats == {"keypad_code": 5, "badge": 1, "fob": 1, "app": 8}
    assert sum(x["fingerprints"] for x in r) == 6
    assert all(x["imported"] and x["id"].startswith("ext:") for x in r)


def test_keypad_codes_come_first_with_fingerprint_names_and_schedule():
    r = rows()
    assert [x["category"] for x in r[:5]] == ["keypad_code"] * 5
    code = next(x for x in r if x["fingerprints"] == 2 and x["category"] == "keypad_code")
    assert code["fingerprint_names"] and all(isinstance(n, str) for n in code["fingerprint_names"])
    assert code["weekdays"] == ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    assert (code["time_from"], code["time_until"]) == ("00:00", "23:59")
    scheduled = next(x for x in r if x["category"] == "app" and not x["enabled"])
    assert scheduled["weekdays"] == ["mon", "tue", "wed", "thu", "fri"]
    assert (scheduled["time_from"], scheduled["time_until"]) == ("08:00", "13:00")
    assert scheduled["status"] == "disabled"


def test_names_hidden_gives_generic_labels_and_no_fingerprint_names():
    r = rows(show_names=False)
    assert all(not x["named"] for x in r)
    assert all(x["fingerprint_names"] == [] for x in r)
    assert {x["label"] for x in r if x["category"] == "keypad_code"} == {f"Keypad code {i}" for i in range(1, 6)}
    assert sum(x["fingerprints"] for x in r) == 6  # les comptes restent visibles


def test_no_pin_ever_leaves_the_view():
    raw = json.dumps(rows(), default=str)
    assert "123456" not in raw and '"code"' not in raw
    assert all(isinstance(x["has_code"], bool) for x in rows())


def test_adoption_is_reflected_and_does_not_rename():
    target = rows()[0]
    r = rows(adoptions={target["auth_id"]: {"kind": "family", "person": "person.fictif", "property_id": "p1"}})
    got = next(x for x in r if x["auth_id"] == target["auth_id"])
    assert got["adopted"] and got["kind"] == "family" and got["person"] == "person.fictif"
    assert got["label"] == target["label"]  # le nom Nuki n'est jamais modifié
    assert sum(1 for x in r if x["adopted"]) == 1


def test_last_pass_and_passes_come_from_the_local_log():
    target = rows()[0]
    r = rows(stats={target["auth_id"]: {"last_pass": "2026-12-05T10:00:00Z", "passes": 4}})
    got = next(x for x in r if x["auth_id"] == target["auth_id"])
    assert got["last_pass"] == "2026-12-05T10:00:00Z" and got["passes"] == 4


def test_normalize_adoption_rules():
    assert normalize_adoption("family", "person.fictif", "p1", PROFILE_KINDS) == {"kind": "family", "person": "person.fictif", "property_id": "p1"}
    assert normalize_adoption("cleaning", None, None, PROFILE_KINDS) == {"kind": "cleaning", "person": None}
    assert normalize_adoption(None, "person.fictif", None, PROFILE_KINDS)["kind"] is None
    assert normalize_adoption("", "", None, PROFILE_KINDS) is None  # libérer
    with pytest.raises(AuthzError):
        normalize_adoption("guest", None, None, PROFILE_KINDS)  # un séjour n'est pas un profil
    with pytest.raises(AuthzError):
        normalize_adoption("family", "sensor.pas_une_personne", None, PROFILE_KINDS)


def test_ids():
    assert imported_id("abc") == "ext:abc" and is_imported_id("ext:abc") and not is_imported_id("abc")
    assert auth_id_of("ext:abc") == "abc" and auth_id_of("abc") == "abc"


def test_rotation_never_deletes_existing_or_adopted_auths():
    orphan = {"id": "d" * 24, "type": 13, "name": "NA-0a1b2c3d", "enabled": True, "code": 654321,
              "allowedFromDate": to_nuki_date(NOW - timedelta(days=9)), "allowedUntilDate": to_nuki_date(NOW - timedelta(days=5))}
    auths = make_auths() + [orphan]
    plan = build_plan(NOW, [], auths, Settings(property_id="gite", prefix=PREFIX))
    ids_existing = {a["id"] for a in auths if not str(a.get("name", "")).startswith(PREFIX)}
    deleted = {d.auth_id for d in plan.deletes}
    assert deleted == {orphan["id"]}  # seul un code « NA-… » orphelin peut partir : jamais une autorisation existante
    assert not (deleted & ids_existing)
    # Ceinture et bretelles : même si une autorisation adoptée se retrouvait dans un plan, elle est retirée.
    assert drop_protected(plan.deletes, protected_ids({orphan["id"]: {"kind": "custom", "person": None}})) == []
    assert drop_protected(plan.deletes, protected_ids({})) == plan.deletes


def test_imported_uses_detects_progress_but_skips_fobs_and_managed():
    auths = make_auths()
    for a in auths:
        a["lastActiveDate"] = to_nuki_date(NOW - timedelta(hours=3))
    managed = lambda a: str(a.get("name", "")).startswith(PREFIX)  # noqa: E731
    uses, current, first = imported_uses({}, auths, managed)
    assert first and uses == []
    assert len(current) == 14  # 16 - Fob - code géré
    later = [dict(a) for a in auths]
    for a in later:
        if a["type"] in (13, 0):
            a["lastActiveDate"] = to_nuki_date(NOW)
    uses, current, first = imported_uses(current, later, managed)
    assert not first and uses
    assert all(u["type"] in (13, 0) and u["type"] != 2 and not managed(u) for u in uses)
    assert len(uses) == 8 + 5  # 8 comptes + 5 codes (le code géré est exclu)


def test_is_duplicate_window():
    hist = [{"auth_id": "a", "date": "2026-12-06T10:00:00+00:00"}]
    assert is_duplicate(hist, "a", "2026-12-06T10:01:30+00:00")
    assert not is_duplicate(hist, "a", "2026-12-06T10:10:00+00:00")
    assert not is_duplicate(hist, "b", "2026-12-06T10:00:10+00:00")
    assert is_duplicate(hist, "a", "pas une date")


def test_wiring_in_package_files():
    """Service, capteur, option et exceptions traduits dans les trois fichiers de chaînes."""
    for f in ("strings.json", "translations/en.json", "translations/fr.json"):
        d = json.loads((PKG / f).read_text(encoding="utf-8"))
        assert "adopt_authorization" in d["services"]
        assert d["entity"]["sensor"]["imported_profile"]["name"].count("{label}") == 1
        assert "show_imported_profiles" in d["options"]["step"]["settings"]["data"]
        assert "unknown_auth" in d["exceptions"]
    assert "adopt_authorization" in (PKG / "services.yaml").read_text(encoding="utf-8")
    assert "adopt_authorization" in json.loads((PKG / "icons.json").read_text())["services"]
