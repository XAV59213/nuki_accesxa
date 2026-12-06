"""Vue complète des autorisations (comptes de l'appli, codes, empreintes, badges), sans aucun code ni nom réel."""

import ast
import pathlib
import re
from datetime import datetime, timezone

import pytest

from custom_components.nuki_accesxa.activity import classify, parse_log
from custom_components.nuki_accesxa.authz import (
    auth_status, category_of, mask_email, minutes_to_hhmm, summarize_auths, summarize_users, weekdays_list,
)
from custom_components.nuki_accesxa.summary import lock_sentence

PREFIX = "NA-"
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "custom_components" / "nuki_accesxa"


def make_auths():
    """Forme observée sur un vrai compte (8 appli, 1 télécommande, 1 type 5, 6 codes dont 4 avec empreintes), valeurs fictives."""
    auths = []
    for i in range(8):
        a = {"id": f"{i:024x}", "type": 0, "name": f"Compte fictif {i}", "enabled": True, "remoteAllowed": True,
             "lockCount": i, "accountUserId": 1000 + i // 4}
        if i == 7:
            a.update(allowedWeekDays=0b1111100, allowedFromTime=480, allowedUntilTime=780, enabled=False)
        auths.append(a)
    auths.append({"id": "f" * 24, "type": 2, "name": "Télécommande fictive", "enabled": True, "remoteAllowed": False})
    auths.append({"id": "e" * 24, "type": 5, "name": "Badge fictif", "enabled": True, "remoteAllowed": True})
    for i, fps in enumerate(({"h1": "Pouce fictif"}, {"h2": "Index fictif", "h3": "Majeur fictif"}, {"h4": "Annulaire fictif"}, {"h5": "A", "h6": "B"}, {}, {})):
        a = {"id": f"c{i:023x}", "type": 13, "name": f"Code fictif {i}", "code": 123456 + i, "enabled": True, "remoteAllowed": False}
        if fps:
            a["fingerprints"] = fps
        if i == 5:
            a["name"] = "NA-MEN-0a1b2c3d"
        auths.append(a)
    return auths


def test_categories_and_counts():
    s = summarize_auths(make_auths(), PREFIX, now=NOW)
    assert s["total"] == 16
    assert s["by_category"] == {"app": 8, "keypad_code": 6, "fingerprint": 6, "fob": 1, "badge": 1, "other": 0}
    assert s["by_type"]["app"] == 8 and s["by_type"]["keypad_code"] == 6
    assert s["managed"] == 1 and s["existing"] == 15
    assert category_of({"type": 1}) == "other" and category_of({"type": 14}) == "other" and category_of({"type": 3}) == "other"


def test_summary_never_exposes_codes_and_masks_managed_names():
    s = summarize_auths(make_auths(), PREFIX, now=NOW)
    text = repr(s)
    for forbidden in ("123456", "123457", "'code'"):
        assert forbidden not in text
    assert all("code" not in i for i in s["items"])
    assert all(i["has_code"] for i in s["items"] if i["type"] == "keypad_code")
    managed = next(i for i in s["items"] if i["managed"])
    assert "name" not in managed and managed["kind"] == "cleaning" and managed["origin"] == "managed"
    assert "NA-MEN" not in text


def test_names_hidden_when_option_off():
    s = summarize_auths(make_auths(), PREFIX, show_names=False, now=NOW)
    assert all("name" not in i and "fingerprint_names" not in i for i in s["items"])
    shown = summarize_auths(make_auths(), PREFIX, show_names=True, now=NOW)
    fp_item = next(i for i in shown["items"] if i["fingerprints"] == 2 and not i["managed"])
    assert fp_item["name"].startswith("Code fictif") and len(fp_item["fingerprint_names"]) == 2


def test_schedule_and_status():
    s = summarize_auths(make_auths(), PREFIX, now=NOW)
    restricted = next(i for i in s["items"] if i["time_from"])
    assert restricted["weekdays"] == ["mon", "tue", "wed", "thu", "fri"]
    assert (restricted["time_from"], restricted["time_until"]) == ("08:00", "13:00")
    assert restricted["status"] == "disabled"
    assert weekdays_list(127) is None and weekdays_list(None) is None and weekdays_list(1) == ["sun"]
    assert minutes_to_hhmm(0) == "00:00" and minutes_to_hhmm(1439) == "23:59" and minutes_to_hhmm(1440) is None
    base = {"enabled": True}
    assert auth_status(base, NOW) == "active"
    assert auth_status({**base, "allowed_from": "2026-12-07T00:00:00.000Z"}, NOW) == "scheduled"
    assert auth_status({**base, "allowed_until": "2026-12-01T00:00:00.000Z"}, NOW) == "expired"
    assert auth_status({"enabled": False}, NOW) == "disabled"


def test_account_users_are_masked():
    users = [{"accountUserId": 1000, "name": "Utilisateur fictif", "email": "jean.dupont@exemple.fr", "type": 0, "language": "fr"},
             {"accountUserId": 1001, "name": "Société fictive", "email": "contact@societe.example", "type": 1}]
    out = summarize_users(users, make_auths(), show_names=True)
    assert [u["auths"] for u in out] == [4, 4] and out[1]["kind"] == "company"
    assert out[0]["email_masked"] == "j***@e***.fr" and "dupont" not in repr(out)
    hidden = summarize_users(users, make_auths(), show_names=False)
    assert [u["name"] for u in hidden] == ["#1", "#2"] and all(u["email_masked"] is None for u in hidden)
    assert mask_email("nope") is None


def log_entry(**kw):
    e = {"id": "l1", "date": "2026-12-06T09:00:00.000Z", "smartlockId": 1, "action": 1, "trigger": 255, "state": 0}
    e.update(kw)
    return e


def test_activity_attributed_to_auth_name():
    index = {"abc": {"type": 0, "name": "Compte fictif 1"}}
    ev = classify(log_entry(trigger=5, authId="abc", name="autre"), index, PREFIX, show_names=True)
    assert ev.actor_name == "Compte fictif 1" and ev.actor_type == "app"
    assert ev.as_dict()["actor_name"] == "Compte fictif 1"
    # sans authId : nom du journal
    ev2 = classify(log_entry(name="Jean fictif"), {}, PREFIX, show_names=True)
    assert ev2.actor_name == "Jean fictif"
    # option désactivée : jamais de nom
    assert classify(log_entry(name="Jean fictif"), {}, PREFIX, show_names=False).actor_name is None
    # code géré : jamais de nom (clé NA- masquée)
    managed = classify(log_entry(name="NA-VOY-0a1b2c3d"), {}, PREFIX, show_names=True)
    assert managed.actor_name is None and managed.reservation_key == "0a1b2c3d"
    assert [e.actor_name for e in parse_log([log_entry(name="X fictif")], [], PREFIX)] == [None]


def test_fingerprint_source_detected():
    ev = classify(log_entry(source=2), {}, PREFIX)
    assert ev.actor_type == "fingerprint" and ev.source == "fingerprint"
    # un code géré garde sa nature (arrivée réelle inchangée)
    assert classify(log_entry(source=2, name="NA-VOY-0a1b2c3d"), {}, PREFIX).actor_type == "managed_code"


def test_assist_sentence_fr_en():
    snap = {"lock_state": "locked", "door_state": "closed", "battery_pct": 82, "online": True, "keypad_paired": True,
            "keypad_battery_critical": True}
    counts = {"app": 8, "keypad_code": 6, "fingerprint": 1}
    fr = lock_sentence("fr", snap, "occupied", counts)
    assert fr.startswith("Serrure verrouillée, porte fermée, batterie 82 %.") and "Logement occupé." in fr
    assert "8 comptes de l'appli, 6 codes Keypad, 1 empreinte." in fr and "Keypad critique" in fr
    en = lock_sentence("en", {"lock_state": "unlocked"}, "vacant", None)
    assert en.startswith("Lock unlocked.") and "Property vacant." in en
    assert "inconnu" in lock_sentence("fr", {}, None, None)


def test_diagnostics_redacts_names_and_links():
    tree = ast.parse((PKG / "diagnostics.py").read_text(encoding="utf-8"))
    redact = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign) and n.targets[0].id == "TO_REDACT")
    keys = {c.value for c in ast.walk(redact) if isinstance(c, ast.Constant)}
    for key in ("token", "name", "email", "code", "actor_name", "fingerprint_names", "email_masked", "accountUserId",
                "latitude", "address", "smartlock_id", "reservation_key", "members"):
        assert key in keys or key in ("token",), key
    text = (PKG / "diagnostics.py").read_text(encoding="utf-8")
    assert 'if k != "items"' in text  # la liste nominative des autorisations n'est jamais dans le rapport


def test_blueprints_are_valid():
    yaml = pytest.importorskip("yaml")

    class Loader(yaml.SafeLoader):
        pass

    Loader.add_constructor("!input", lambda loader, node: ("INPUT", loader.construct_scalar(node)))
    files = sorted((ROOT / "blueprints" / "automation" / "nuki_accesxa").glob("*.yaml"))
    assert len(files) >= 3
    for f in files:
        data = yaml.load(f.read_text(encoding="utf-8"), Loader)
        bp = data["blueprint"]
        assert bp["domain"] == "automation" and bp["source_url"].endswith(f.name)
        declared = set(bp["input"])
        used = set(re.findall(r"!input (\w+)", f.read_text(encoding="utf-8")))
        assert used <= declared, (f.name, used - declared)
        assert "triggers" in data and "actions" in data
        raw = f.read_text(encoding="utf-8")
        assert not re.search(r"\b\d{6}\b\s*$", raw, re.M)  # aucun code en dur
        assert "ghp_" not in raw


def test_card_auth_tab_is_guarded():
    js = (PKG / "frontend" / "nuki-accesxa-card.js").read_text(encoding="utf-8")
    assert "nuki_accesxa/authorizations" in js
    # Suppression : un seul site d'appel, après la boîte de dialogue ; jamais de boucle sur les autorisations.
    assert js.count('"delete_authorization"') == 1
    do_auth = js[js.index("async _doAuth()"):]
    assert 'data-act="au_yes"' in js and "this._dialog" in do_auth[:200]
    assert not re.search(r"forEach\([^)]*delete_authorization", js)
    # Les actions n'existent que pour les autorisations existantes quand l'option est active.
    assert "canManage" in js and "it.managed" in js


def test_ws_authorizations_is_admin_only_and_has_no_code():
    text = (PKG / "websocket.py").read_text(encoding="utf-8")
    block = text[text.index("def ws_authorizations") - 200:]
    assert "@websocket_api.require_admin" in block
    assert '"code"' not in block
