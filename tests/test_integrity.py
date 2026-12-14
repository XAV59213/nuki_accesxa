"""Cohérence du paquet : version, traductions, services, cartes JS, absence de données privées."""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "custom_components" / "nuki_accesxa"


def load(path):
    return json.loads((PKG / path).read_text(encoding="utf-8"))


def keys(d, prefix=""):
    out = set()
    for k, v in d.items():
        out.add(prefix + k)
        if isinstance(v, dict):
            out |= keys(v, prefix + k + ".")
    return out


def test_manifest_version_matches_const():
    manifest = load("manifest.json")
    const = (PKG / "const.py").read_text(encoding="utf-8")
    assert re.search(rf'INTEGRATION_VERSION: Final = "{re.escape(manifest["version"])}"', const)
    assert manifest["domain"] == "nuki_accesxa"


def test_hacs_json():
    hacs = json.loads((ROOT / "hacs.json").read_text())
    assert hacs["name"] == "Nuki Accès XA" and hacs["homeassistant"] == "2026.8.0"
    assert hacs.get("zip_release") is True and hacs.get("filename") == "nuki_accesxa.zip"


def test_translations_in_sync():
    en, fr, strings = load("translations/en.json"), load("translations/fr.json"), load("strings.json")
    assert strings == en
    assert keys(en) == keys(fr), sorted(keys(en) ^ keys(fr))


def test_services_are_translated_and_have_icons():
    yaml = pytest.importorskip("yaml")
    services = yaml.safe_load((PKG / "services.yaml").read_text(encoding="utf-8"))
    en, fr, icons = load("translations/en.json"), load("translations/fr.json"), load("icons.json")
    for lang in (en, fr):
        assert set(services) == set(lang["services"]), set(services) ^ set(lang["services"])
        for name, spec in services.items():
            fields = set((spec or {}).get("fields") or {})
            assert fields <= set(lang["services"][name].get("fields", {})), (name, fields)
    assert set(services) == set(icons["services"])


def test_new_services_registered():
    src = (PKG / "services.py").read_text(encoding="utf-8")
    for svc in ("get_access_info", "create_profile", "update_profile", "delete_profile",
                "set_profile_enabled", "list_profiles", "get_profile_history", "link_fob"):
        assert f'"{svc}"' in (PKG / "const.py").read_text(encoding="utf-8")
    assert "SERVICE_ACCESS_INFO" in src and "SupportsResponse.ONLY" in src


def test_translation_keys_used_in_code_exist():
    en = load("translations/en.json")
    for platform in ("sensor", "binary_sensor", "switch", "calendar"):
        text = (PKG / f"{platform}.py").read_text(encoding="utf-8")
        used = set(re.findall(r'translation_key(?:\s*=\s*|: str = )"([a-z_]+)"', text))
        used |= set(re.findall(r'_attr_translation_key = "([a-z_]+)"', text))
        missing = {k for k in used if k not in en["entity"].get(platform, {})}
        assert not missing, (platform, missing)
    code = "".join(p.read_text(encoding="utf-8") for p in PKG.glob("*.py"))
    for key in set(re.findall(r'translation_key="([a-z_]+)"', code)):
        assert key in en["exceptions"] or key in en["entity"].get("sensor", {}) or key in en["selector"] \
            or any(key in v for v in en["entity"].values()), key
    for key in set(re.findall(r'_error\("([a-z_]+)"', code)):
        assert key in en["exceptions"], key


def test_selectors_translated():
    en = load("translations/en.json")
    for sel in ("occupied_mode", "weekday", "lock_action", "profile_kind", "residence_type"):
        assert sel in en["selector"]
    assert set(en["selector"]["profile_kind"]["options"]) == {
        "cleaning", "doctor", "nurse", "guardian", "friends", "family", "custom"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
@pytest.mark.parametrize("js", sorted((PKG / "frontend").glob("*.js")), ids=lambda p: p.name)
def test_js_syntax(js):
    subprocess.run(["node", "--check", str(js)], check=True)


def test_card_files_exist():
    const = (PKG / "const.py").read_text(encoding="utf-8")
    names = re.search(r"CARD_FILES: Final = \(([^)]*)\)", const).group(1)
    for name in re.findall(r'"([^"]+\.js)"', names):
        assert (PKG / "frontend" / name).is_file(), name


def test_cards_registered_and_versioned():
    for f, tag in (("nuki-accesxa-card.js", "nuki-accesxa-card"), ("nuki-accesxa-calendar-card.js", "nuki-accesxa-calendar-card"),
                   ("nuki-accesxa-map-card.js", "nuki-accesxa-map-card"),
                   ("nuki-accesxa-history-card.js", "nuki-accesxa-history-card"),
                   ("nuki-accesxa-overview-card.js", "nuki-accesxa-overview-card")):
        text = (PKG / "frontend" / f).read_text(encoding="utf-8")
        assert f'type: "{tag}"' in text and "ha-form" in text and "getConfigElement" in text
    version = load("manifest.json")["version"]
    assert f'"{version}"' in (PKG / "frontend" / "nuki-accesxa-card.js").read_text(encoding="utf-8")


LEAFLET = PKG / "frontend" / "leaflet"


def test_leaflet_is_vendored_and_not_loaded_from_a_cdn():
    """Leaflet est embarqué (aucun code tiers téléchargé) : la bibliothèque carte ne référence aucun CDN ni hôte externe de scripts."""
    lib = (PKG / "frontend" / "nuki-accesxa-map-lib.js").read_text(encoding="utf-8")
    for banned in ("unpkg", "cdn", "jsdelivr", "cdnjs", "integrity", "crossOrigin"):
        assert banned.lower() not in lib.lower(), banned
    hosts = set(re.findall(r"https?://([^/\"'\s`)]+)", lib))
    # seules les tuiles et l'attribution OpenStreetMap sont autorisées (les liens Google/Waze/Apple viennent de la configuration)
    assert hosts <= {"tile.openstreetmap.org", "www.openstreetmap.org"}, hosts
    assert 'leaflet.js?v=" + LEAFLET_VERSION' in lib and "document.currentScript" in lib
    assert 'LEAFLET_VERSION = "1.9.4"' in lib


def test_leaflet_files_are_shipped_with_their_license_and_unmodified():
    import base64
    import hashlib

    readme = (LEAFLET / "README.md").read_text(encoding="utf-8")
    for name in ("leaflet.js", "leaflet.css"):
        digest = base64.b64encode(hashlib.sha256((LEAFLET / name).read_bytes()).digest()).decode()
        assert digest in readme, name  # somme documentée = somme du fichier livré (identique à l'archive npm)
    assert (LEAFLET / "leaflet.js").read_text(encoding="utf-8").startswith("/* @preserve\n * Leaflet 1.9.4")
    licence = (LEAFLET / "LICENSE").read_text(encoding="utf-8")
    assert "BSD 2-Clause" in licence and "Agafonkin" in licence
    css = (LEAFLET / "leaflet.css").read_text(encoding="utf-8")
    for image in set(re.findall(r"url\(images/([^)]+)\)", css)):
        assert (LEAFLET / "images" / image).is_file(), image  # images référencées par la feuille de style
    assert "unpkg" not in css


def test_no_cdn_mention_left_in_docs():
    for doc in ("README.md", "README.en.md", "README.de.md", "README.it.md", "README.nl.md", "SECURITY.md", "info.md", "docs/ARCHITECTURE.md"):
        assert "unpkg" not in (ROOT / doc).read_text(encoding="utf-8").lower(), doc
    for name in ("README.md", "README.en.md", "README.de.md", "README.it.md", "README.nl.md"):
        assert "BSD" in (ROOT / name).read_text(encoding="utf-8"), name  # licence de Leaflet signalée dans chaque README


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_leaflet_urls_are_resolved_relative_to_the_served_script():
    script = """
const fs = require("fs"), vm = require("vm");
const run = (cs, scripts) => {
  const out = [];
  const ctx = { URL, window: {}, document: { currentScript: cs, baseURI: "http://ha.local:8123/lovelace/0",
    querySelectorAll: () => scripts, createElement: () => ({}), head: { appendChild: (e) => out.push(e.src) } } };
  ctx.window.window = ctx.window; vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
  ctx.window.NukiAccesXaMap.ensureLeaflet().catch(() => {});
  return out[0];
};
console.log(JSON.stringify([
  run({ src: "https://ha.example.org/nuki_accesxa_static/nuki-accesxa-map-lib.js?v=9" }, []),
  run(null, [{ src: "http://ha.local:8123/nuki_accesxa_static/nuki-accesxa-map-lib.js?v=9" }]),
  run(null, []),
]));
"""
    out = subprocess.run(["node", "-e", script, str(PKG / "frontend" / "nuki-accesxa-map-lib.js")], check=True, capture_output=True, text=True).stdout
    assert json.loads(out) == [
        "https://ha.example.org/nuki_accesxa_static/leaflet/leaflet.js?v=1.9.4",
        "http://ha.local:8123/nuki_accesxa_static/leaflet/leaflet.js?v=1.9.4",
        "http://ha.local:8123/nuki_accesxa_static/leaflet/leaflet.js?v=1.9.4",
    ]


def test_no_secrets_or_real_data_in_repo():
    # motifs assemblés pour que ce fichier ne contienne pas lui-même les valeurs recherchées
    patterns = [r"gh" r"p_[A-Za-z0-9]{10,}", r"Bea" r"rer [A-Za-z0-9._-]{20,}", "2284" + "5514111", "6b" + "12", "6b" + "13", "cui" + "sine"]
    skip = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "htmlcov"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or skip & set(path.parts) or path.suffix in {".png", ".jpg", ".svg"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in patterns:
            assert not re.search(pat, text, re.I), (path, pat)
