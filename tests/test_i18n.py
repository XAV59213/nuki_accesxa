"""Langues français / anglais / allemand / italien / néerlandais : traductions, cartes, blueprints, notifications, documentation."""

from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import i18n_scan  # noqa: E402

from custom_components.nuki_accesxa import messages  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "custom_components" / "nuki_accesxa"
FRONT = PKG / "frontend"
PLACEHOLDER = re.compile(r"\{[a-z_0-9]+\}")
EXTRA_LANGS = ("de", "it", "nl")  # langues ajoutées en 0.14.1 : mêmes clés et mêmes champs que l'anglais


def _flat(d: dict, prefix: str = ""):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from _flat(v, f"{prefix}{k}.")
        else:
            yield f"{prefix}{k}", v


@pytest.fixture(scope="module")
def tr_files():
    load = lambda p: json.loads((PKG / p).read_text(encoding="utf-8"))  # noqa: E731
    return load("strings.json"), load("translations/en.json"), load("translations/fr.json")


@pytest.fixture(scope="module")
def tr_extra():
    return {lang: json.loads((PKG / "translations" / f"{lang}.json").read_text(encoding="utf-8")) for lang in EXTRA_LANGS}


# ------------------------------------------------------------------ strings.json / en / fr
def test_strings_equal_english(tr_files):
    strings, en, _ = tr_files
    assert strings == en


def test_french_has_the_same_keys_and_placeholders(tr_files):
    _, en, fr = tr_files
    E, F = dict(_flat(en)), dict(_flat(fr))
    assert set(E) == set(F), sorted(set(E) ^ set(F))[:10]
    for key in E:
        assert sorted(PLACEHOLDER.findall(E[key])) == sorted(PLACEHOLDER.findall(F[key])), key


def test_no_empty_translation(tr_files):
    _, en, fr = tr_files
    for name, data in (("en", en), ("fr", fr)):
        empty = [k for k, v in _flat(data) if not str(v).strip()]
        assert not empty, (name, empty)


@pytest.mark.parametrize("lang", EXTRA_LANGS)
def test_german_and_italian_have_the_same_keys_and_placeholders(tr_files, tr_extra, lang):
    _, en, _ = tr_files
    E, X = dict(_flat(en)), dict(_flat(tr_extra[lang]))
    assert set(E) == set(X), sorted(set(E) ^ set(X))[:10]
    for key in E:
        assert sorted(PLACEHOLDER.findall(E[key])) == sorted(PLACEHOLDER.findall(X[key])), (lang, key)
        assert bool(X[key].strip()), (lang, key)
        assert E[key].count("\n") == X[key].count("\n"), (lang, key)


@pytest.mark.parametrize("lang", EXTRA_LANGS)
def test_german_and_italian_are_translated(tr_files, tr_extra, lang):
    _, en, fr = tr_files
    E, X, F = dict(_flat(en)), dict(_flat(tr_extra[lang])), dict(_flat(fr))
    for key, value in E.items():
        if X[key] == value:
            assert len(value.split()) <= 3 or value.startswith("{"), f"{key} n'est pas traduit en {lang} : {value!r}"
        # Aucun reste de français : pas de lettre accentuée propre au français (l'allemand a ä, ö, ü ; l'italien a à, è, é, ì, ò, ù)
        text = X[key].replace("Nuki Accès XA", "").replace("Accès", "")
        if lang == "de":
            assert not re.search(r"[àâçéèêëîïôûùÿœ]", text), (lang, key, text)
        assert X[key] != F[key] or len(F[key].split()) <= 5, (lang, key)


def test_selector_and_service_names_exist_in_all_languages(tr_files, tr_extra):
    strings, _, _ = tr_files
    for lang, data in tr_extra.items():
        for service in strings["services"]:
            assert data["services"][service]["name"], (lang, service)
        for exc in strings["exceptions"]:
            assert data["exceptions"][exc]["message"], (lang, exc)


def test_french_is_translated_and_english_is_not_french(tr_files):
    _, en, fr = tr_files
    E, F = dict(_flat(en)), dict(_flat(fr))
    # Mêmes mots dans les deux langues : uniquement des noms propres, termes techniques ou jetons courts.
    for key, value in E.items():
        if F[key] == value:
            assert len(value.split()) <= 3 or value.startswith("{"), f"{key} n'est pas traduit en français : {value!r}"
    french_in_english = [
        k for k, v in E.items() if i18n_scan.FR_ACCENT.search(v.replace("Nuki Accès XA", "")) and k not in {}
    ]
    assert not french_in_english, french_in_english


def test_services_and_icons_are_covered(tr_files):
    strings, _, fr = tr_files
    icons = json.loads((PKG / "icons.json").read_text(encoding="utf-8"))
    for service in strings["services"]:
        assert service in fr["services"] and fr["services"][service]["name"]
        assert service in icons["services"], service
    for exc in strings["exceptions"]:
        assert exc in fr["exceptions"]


# ------------------------------------------------------------------ messages.py (notifications)
def test_messages_fr_en_parity():
    fr, en = messages.MESSAGES["fr"], messages.MESSAGES["en"]
    assert set(fr) == set(en)
    for key in fr:
        assert sorted(PLACEHOLDER.findall(fr[key])) == sorted(PLACEHOLDER.findall(en[key])), key
        assert fr[key] != en[key] or len(fr[key].split()) <= 2, key


@pytest.mark.parametrize("lang", EXTRA_LANGS)
def test_messages_german_italian_parity(lang):
    en, other = messages.MESSAGES["en"], messages.MESSAGES[lang]
    assert set(en) == set(other), sorted(set(en) ^ set(other))[:10]
    for key in en:
        assert sorted(PLACEHOLDER.findall(en[key])) == sorted(PLACEHOLDER.findall(other[key])), (lang, key)
        assert other[key] != en[key] or len(en[key].split()) <= 3, (lang, key)
        assert other[key].strip(), (lang, key)
        assert messages.tr(lang, "departure", name="X") != messages.tr("en", "departure", name="X")


def test_messages_language_selection():
    assert messages.norm_lang("fr-FR") == "fr" and messages.norm_lang("es") == "en" and messages.norm_lang(None) == "en"
    assert messages.norm_lang("de") == "de" and messages.norm_lang("de-AT") == "de" and messages.norm_lang("it_IT") == "it"
    assert messages.norm_lang("nl") == "nl" and messages.norm_lang("nl-BE") == "nl"
    assert messages.short_date("de", __import__("datetime").date(2026, 12, 20)) == "20.12."
    assert messages.short_date("it", __import__("datetime").date(2026, 12, 20)) == "20/12"
    assert messages.short_date("nl", __import__("datetime").date(2026, 12, 20)) == "20-12"
    assert messages.tr("fr", "departure", name="X") != messages.tr("en", "departure", name="X")
    assert messages.tr("xx", "departure", name="X") == messages.tr("en", "departure", name="X")


# ------------------------------------------------------------------ cartes JS
@pytest.fixture(scope="module")
def js_dump():
    if not shutil.which("node"):
        pytest.skip("node absent")
    out = subprocess.run(
        ["node", str(ROOT / "tests" / "js_dump_i18n.js"), str(FRONT)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _leaves(d, prefix=""):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from _leaves(v, f"{prefix}{k}.")
        else:
            yield f"{prefix}{k}", v


@pytest.mark.parametrize("key", [
    "nuki-accesxa-card.js", "nuki-accesxa-calendar-card.js", "nuki-accesxa-history-card.js",
    "nuki-accesxa-overview-card.js", "nuki-accesxa-map-card.js", "map-lib",
])
def test_card_dictionaries_fr_en(js_dump, key):
    dico = js_dump[key]
    assert set(dico) >= {"fr", "en", "de", "it", "nl"}
    for lang in EXTRA_LANGS:  # allemand, italien et néerlandais : mêmes clés, mêmes champs, valeur vide seulement si vide en anglais
        x, e = dict(_leaves(dico[lang])), dict(_leaves(dico["en"]))
        assert set(x) == set(e), (lang, sorted(set(x) ^ set(e))[:10])
        for k in e:
            assert bool(str(x[k]).strip()) == bool(str(e[k]).strip()), (lang, k)
            assert sorted(PLACEHOLDER.findall(str(x[k]))) == sorted(PLACEHOLDER.findall(str(e[k]))), (lang, k)
        untranslated = [k for k, v in e.items() if isinstance(v, str) and x[k] == v and len(v.split()) > 3]
        assert not untranslated, (lang, untranslated)
    fr, en = dict(_leaves(dico["fr"])), dict(_leaves(dico["en"]))
    assert set(fr) == set(en), sorted(set(fr) ^ set(en))[:10]
    for k in fr:
        assert bool(str(fr[k]).strip()) == bool(str(en[k]).strip()), k  # une valeur vide doit l'être dans les deux langues
        assert sorted(PLACEHOLDER.findall(str(fr[k]))) == sorted(PLACEHOLDER.findall(str(en[k]))), k
    english_in_fr = [
        k for k, v in en.items()
        if fr[k] == v and isinstance(v, str) and len(v.split()) > 3
    ]
    assert not english_in_fr, english_in_fr
    french_in_en = [k for k, v in en.items() if isinstance(v, str) and i18n_scan.FR_ACCENT.search(v.replace("Accès", ""))]
    assert not french_in_en, french_in_en


def test_cards_are_registered_with_bilingual_texts(js_dump):
    for name in ("card", "calendar-card", "history-card", "overview-card", "map-card"):
        cards = js_dump[f"customCards:nuki-accesxa-{name}.js"]
        assert cards, name
        for card in cards:
            assert " / " in card["description"], card


@pytest.mark.parametrize("path", sorted(FRONT.glob("*.js")), ids=lambda p: p.name)
def test_no_hardcoded_text_in_cards(path):
    suspects = i18n_scan.js_suspects(path.read_text(encoding="utf-8"))
    assert not suspects, f"textes en dur (à déplacer dans le dictionnaire i18n) : {suspects[:8]}"


def test_cards_use_the_ha_locale():
    for name in ("nuki-accesxa-card.js", "nuki-accesxa-calendar-card.js", "nuki-accesxa-history-card.js",
                 "nuki-accesxa-overview-card.js"):
        js = (FRONT / name).read_text(encoding="utf-8")
        assert "hass.locale" in js or "hass?.locale" in js, name
        assert not re.search(r"toLocale\w*String\(\s*['\"](fr|en)", js), f"{name} : locale codée en dur"


def test_scanner_detects_hardcoded_text():
    assert i18n_scan.js_suspects("const h = `<b>Chargement…</b>`;")
    assert i18n_scan.js_suspects("x.textContent = 'Delete this lock';")
    assert not i18n_scan.js_suspects("const NAC_I18N = { fr: { a: 'Chargement…' } };\nconst x = t.a;")
    assert i18n_scan.py_suspects("x = 'Arrivée au logement'")
    assert not i18n_scan.py_suspects('def f():\n    """Docstring en français : é."""\n    return 1')


# ------------------------------------------------------------------ Python
SKIP_PY = {"messages.py", "messages_extra.py", "summary.py", "const.py", "welcome_texts.py"}  # dictionnaires de textes et mots-clés du calendrier


@pytest.mark.parametrize("path", sorted(p for p in PKG.glob("*.py") if p.name not in SKIP_PY), ids=lambda p: p.name)
def test_no_french_literals_in_python(path):
    suspects = i18n_scan.py_suspects(path.read_text(encoding="utf-8"))
    assert not suspects, f"texte français en dur : {suspects[:5]} (utiliser messages.py ou les traductions)"


# ------------------------------------------------------------------ blueprints
BLUEPRINTS = sorted((ROOT / "blueprints" / "automation" / "nuki_accesxa").glob("*.yaml"))


def _load_blueprint(path):
    yaml = pytest.importorskip("yaml")

    class Loader(yaml.SafeLoader):
        pass

    Loader.add_constructor("!input", lambda loader, node: "INPUT:" + loader.construct_scalar(node))
    return yaml.load(path.read_text(encoding="utf-8"), Loader)


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda p: p.name)
def test_blueprints_are_bilingual(path):
    bp = _load_blueprint(path)["blueprint"]
    assert " / " in bp["name"], "nom « FR / EN » attendu"
    paragraphs = [p for p in re.split(r"\n+", bp["description"]) if p.strip()]
    assert len(paragraphs) >= 2, "description : un paragraphe français puis un paragraphe anglais"
    assert i18n_scan.FR_ACCENT.search(paragraphs[0]) or i18n_scan.FR_WORDS.search(paragraphs[0])
    inputs = bp["input"]
    assert "language" in inputs, "entrée de langue manquante"
    options = [o["value"] if isinstance(o, dict) else o for o in inputs["language"]["selector"]["select"]["options"]]
    assert options == ["fr", "en"] and inputs["language"]["default"] == "fr"
    for key, spec in inputs.items():
        assert " / " in spec["name"], f"{key} : nom bilingue attendu"


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda p: p.name)
def test_blueprint_templates_compile(path):
    jinja2 = pytest.importorskip("jinja2")
    env = jinja2.Environment()

    def walk(x):
        if isinstance(x, str):
            if "{%" in x or "{{" in x:
                yield x
        elif isinstance(x, dict):
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)

    data = _load_blueprint(path)
    for template in walk({k: v for k, v in data.items() if k != "blueprint"}):
        env.parse(template)


# ------------------------------------------------------------------ documentation
def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def _images(text):
    found = re.findall(r"!\[[^\]]*\]\(([^)]+)\)|<img src=\"([^\"]+)\"", text)
    return sorted(a or b for a, b in found if (a or b).startswith("docs/"))  # images du dépôt (pas les badges)


def test_readme_language_switch_and_parity():
    fr, en = _read("README.md"), _read("README.en.md")
    assert "README.en.md" in fr[:1500] and "README.md" in en[:1500]
    assert "🇫🇷" in fr[:1500] and "🇬🇧" in en[:1500]
    assert _images(fr) == _images(en), "mêmes images dans les deux README"
    h2 = lambda t: len(re.findall(r"(?m)^## ", t))  # noqa: E731
    h3 = lambda t: len(re.findall(r"(?m)^### ", t))  # noqa: E731
    assert (h2(fr), h3(fr)) == (h2(en), h3(en)), "même structure de titres"
    assert re.search(r"Current version:\*\* " + re.escape(json.loads(_read("custom_components/nuki_accesxa/manifest.json"))["version"]), en)


def test_english_readme_has_no_french_prose():
    en = _read("README.en.md")
    lines = [ln for ln in en.splitlines() if not ln.startswith(("|", "```", "    ", "!", "<"))]
    prose = " ".join(lines)
    prose = re.sub(r"`[^`]*`|\[[^\]]*\]\([^)]*\)|Nuki Accès XA|« [^»]*»", " ", prose)
    hits = re.findall(r"\b(?:avec|pour|dans|vous|votre|sont|une|des|les|est|aux|chez)\b", prose)
    assert len(hits) <= 6, hits[:10]


def test_info_and_docs_are_bilingual():
    info = _read("info.md")
    assert "README.en.md" in info and "🇬🇧" in info and "🇫🇷" in info
    assert (ROOT / "docs" / "API_COVERAGE.en.md").exists()
    assert "API_COVERAGE.en.md" in _read("docs/API_COVERAGE.md")
    for rel in ("SECURITY.md", "CONTRIBUTING.md"):
        text = _read(rel)
        assert "🇫🇷" in text and "🇬🇧" in text, rel


def test_issue_templates_are_bilingual():
    for name in ("bug.yml", "feature.yml"):
        text = _read(f".github/ISSUE_TEMPLATE/{name}")
        assert text.count(" / ") >= 4, name
    assert " / " in _read(".github/PULL_REQUEST_TEMPLATE.md") or "English" in _read(".github/PULL_REQUEST_TEMPLATE.md")


def test_changelog_has_english_summaries():
    text = _read("CHANGELOG.md")
    versions = re.findall(r"(?m)^## \[(?!Non publié)[^\]]+\]", text)
    summaries = re.findall(r"(?m)^> 🇬🇧 ", text)
    assert len(summaries) >= len(versions), "un résumé anglais par version"
    first = re.search(r"(?m)^## \[([^\]]+)\]", text)
    version = json.loads(_read("custom_components/nuki_accesxa/manifest.json"))["version"]
    assert first and first.group(1) in {"Non publié", version}, first.group(1) if first else None


# ------------------------------------------------------------------ placeholders fournis par le code
# Le frontend Home Assistant (show-dialog-options-flow / show-dialog-config-flow, renderMenuHeader)
# localise le titre d'un menu SANS description_placeholders. Un « {placeholder} » dans ce titre
# produit l'erreur « The intl string context variable … was not provided ».
_PLACEHOLDER_KEYS = re.compile(r"""["']([a-z][a-z0-9_]*)["']\s*:""")


def _functions(src: str) -> dict[str, str]:
    """Corps approximatif de chaque fonction (du « def » jusqu'au suivant, même indentation)."""
    names = [(m.group(1), m.start()) for m in re.finditer(r"(?m)^    (?:async )?def (\w+)\(", src)]
    out: dict[str, str] = {}
    for i, (name, start) in enumerate(names):
        end = names[i + 1][1] if i + 1 < len(names) else len(src)
        out[name] = src[start:end]
    return out


def _provided_in(body: str) -> set[str]:
    keys: set[str] = set()
    for block in re.findall(r"(?:description_placeholders|translation_placeholders)\s*=\s*\{([^}]*)\}", body):
        keys.update(_PLACEHOLDER_KEYS.findall(block))
    return keys


def test_placeholders_are_provided_and_menu_titles_have_none(tr_files):
    """Chaque « {var} » d'un flux, d'une réparation, d'une exception ou d'une entité a un fournisseur ; les titres de menus n'en ont pas."""
    strings, _, _ = tr_files
    flow_src = (PKG / "config_flow.py").read_text(encoding="utf-8")
    functions = _functions(flow_src)
    missing: list[str] = []
    for section, steps in (("config", strings.get("config", {}).get("step", {})),
                           ("options", strings.get("options", {}).get("step", {}))):
        for step_id, step in steps.items():
            if not isinstance(step, dict):
                continue
            title, descr = step.get("title") or "", step.get("description") or ""
            title_vars = set(re.findall(r"\{([a-z_0-9]+)\}", title))
            desc_vars = set(re.findall(r"\{([a-z_0-9]+)\}", descr))
            # Un pas de menu (clés menu_options) : le frontend n'interpole pas le titre.
            if "menu_options" in step:
                assert not title_vars, (
                    f"{section}.step.{step_id}.title contains {sorted(title_vars)} but Home Assistant "
                    "does not pass placeholders to menu titles (renderMenuHeader)"
                )
            needed = (desc_vars | (set() if "menu_options" in step else title_vars))
            if not needed:
                continue
            fn = functions.get(f"async_step_{step_id}", "")
            # Un menu atteint depuis un autre pas peut fournir les placeholders dans sa propre fonction.
            provided = _provided_in(fn)
            # Les helpers de confirmation / édition partagent souvent _edit_prop et un dict « placeholders ».
            if "placeholders" in fn:
                # Collecte aussi les clés construites plus haut dans la fonction (ex. change_type_form).
                provided |= set(re.findall(r"""["'](property|current|to|effects|total|upcoming|list|frigate|residence)["']""", fn))
            if not needed <= provided:
                missing.append(f"{section}.step.{step_id}: need {sorted(needed - provided)} (have {sorted(provided)})")

    abort = strings.get("options", {}).get("abort", {}) | strings.get("config", {}).get("abort", {})
    for key, msg in abort.items():
        needed = set(re.findall(r"\{([a-z_0-9]+)\}", msg))
        if not needed:
            continue
        # Cherche la clé d'abort dans tout le flux.
        if not any(needed <= _provided_in(body) or f'reason="{key}"' in body and needed <= set(re.findall(r"\{?([a-z_]+)\}?", body))
                   for body in functions.values()):
            # Moins strict : au moins une occurrence description_placeholders près du reason.
            blob = flow_src
            if not all(k in blob for k in needed):
                missing.append(f"abort.{key}: {sorted(needed)}")

    # Entités : {person}, {label}, {lock} doivent être dans translation_placeholders du module.
    for platform, entities in strings.get("entity", {}).items():
        src = (PKG / f"{platform}.py").read_text(encoding="utf-8") if (PKG / f"{platform}.py").exists() else ""
        for _key, ent in entities.items():
            if not isinstance(ent, dict):
                continue
            needed = set(re.findall(r"\{([a-z_0-9]+)\}", ent.get("name") or ""))
            for var in needed:
                assert f'"{var}":' in src or f"'{var}':" in src, f"entity.{platform} missing placeholder {var}"

    # Exceptions et réparations : chaque placeholder apparaît dans le dépôt Python.
    py = "".join(p.read_text(encoding="utf-8") for p in PKG.glob("*.py"))
    for key, exc in strings.get("exceptions", {}).items():
        needed = set(re.findall(r"\{([a-z_0-9]+)\}", exc.get("message") or ""))
        for var in needed:
            assert var in py, f"exception.{key} placeholder {{{var}}} never provided"
    for issue_id, issue in strings.get("issues", {}).items():
        if not isinstance(issue, dict):
            continue
        needed = set()
        for field in ("title", "description"):
            needed |= set(re.findall(r"\{([a-z_0-9]+)\}", issue.get(field) or ""))
        fix = issue.get("fix_flow", {}).get("step", {})
        for step in fix.values():
            if isinstance(step, dict):
                for field in ("title", "description"):
                    needed |= set(re.findall(r"\{([a-z_0-9]+)\}", step.get(field) or ""))
        for var in needed:
            assert f'"{var}"' in py or f"'{var}'" in py, f"issue.{issue_id} placeholder {{{var}}} never provided"

    assert not missing, missing


READMES = {"fr": "README.md", "en": "README.en.md", "de": "README.de.md", "it": "README.it.md", "nl": "README.nl.md"}
PRESS_URLS = (
    "https://www.smarthomeassistent.de/nuki-acces-xa-home-assistant-keypad-codes/",
    "https://www.simon42.com/nuki-keypad-codes-home-assistant-automatisch/",
    "https://www.smartdomotica.it/news/nuki-acces-xa-codici-keypad-automatici-ospiti",
    "https://slimme-woning.nl/nuki-keypad-gastcodes/",
    "https://www.tink.nl/blog/nuki-keypad-gastcodes-home-assistant/",
)


def _slug(heading: str) -> str:
    heading = heading.strip().lower()
    heading = re.sub(r"[^\w\- ]", "", heading)
    return heading.replace(" ", "-")


def test_readme_switcher_parity_and_press_in_all_languages():
    texts = {lang: _read(rel) for lang, rel in READMES.items()}
    ref = texts["en"]
    h2 = lambda t: len(re.findall(r"(?m)^## ", t))  # noqa: E731
    h3 = lambda t: len(re.findall(r"(?m)^### ", t))  # noqa: E731
    for lang, text in texts.items():
        first = text.splitlines()[0]
        for rel in READMES.values():
            if rel != READMES[lang]:
                assert f"]({rel})" in first, (lang, rel)
        for flag in ("🇫🇷", "🇬🇧", "🇩🇪", "🇮🇹", "🇳🇱"):
            assert flag in first, (lang, flag)
        assert _images(text) == _images(ref), f"mêmes images : {READMES[lang]}"
        assert (h2(text), h3(text)) == (h2(ref), h3(ref)), f"même structure de titres : {READMES[lang]}"
        assert text.count("```") == ref.count("```"), f"mêmes blocs de code : {READMES[lang]}"
        heads = {_slug(h) for h in re.findall(r"(?m)^#{1,6} (.+)$", text)}
        for anchor in re.findall(r"\]\(#([^)]+)\)", text):
            assert anchor in heads, (READMES[lang], anchor)
        for url in PRESS_URLS:
            assert url in text, (READMES[lang], url)
        assert "utm_" not in text
    info = _read("info.md")
    for rel in ("README.en.md", "README.de.md", "README.it.md", "README.nl.md"):
        assert f"https://github.com/XAV59213/nuki_accesxa/blob/main/{rel}" in info.splitlines()[0], rel


# ------------------------------------------------------------------ blueprints allemands, italiens et néerlandais
BP_DIR = ROOT / "blueprints" / "automation" / "nuki_accesxa"
BP_LANGS = ("de", "it", "nl")
BP_TAGS = {
    "fr_en": ("[🏠 Maison principale / Primary home]", "[🧳 Location / Rental]", "[🔑 Tous types / All types]"),
    "de": ("[🏠 Hauptwohnsitz]", "[🧳 Vermietung]", "[🔑 Alle Typen]"),
    "it": ("[🏠 Residenza principale]", "[🧳 Affitto]", "[🔑 Tutti i tipi]"),
    "nl": ("[🏠 Hoofdwoning]", "[🧳 Verhuur]", "[🔑 Alle typen]"),
}
TRANSLATED_BLUEPRINTS = [(lang, src) for lang in BP_LANGS for src in BLUEPRINTS]


def _strip_aliases(node):
    if isinstance(node, dict):
        return {k: _strip_aliases(v) for k, v in node.items() if k != "alias"}
    if isinstance(node, list):
        return [_strip_aliases(x) for x in node]
    return node


def _normalise_for_logic(data):
    """Retire les textes (noms, descriptions, libellés, alias) et le contenu des messages : ne reste que la logique."""
    import copy

    data = _strip_aliases(copy.deepcopy(data))
    bp = data["blueprint"]
    for key in ("name", "description", "source_url"):
        bp.pop(key, None)
    for key, spec in bp["input"].items():
        spec.pop("name", None)
        spec.pop("description", None)
        if key == "language":
            spec.pop("default", None)
            spec["selector"] = {"select": "language"}
        elif "select" in spec.get("selector", {}):
            for opt in spec["selector"]["select"].get("options", []):
                if isinstance(opt, dict):
                    opt.pop("label", None)

    def walk(node):
        if isinstance(node, dict):
            return {
                k: ("MESSAGE" if k in ("message", "title") and isinstance(v, str) and "language" in v else walk(v))
                for k, v in node.items()
            }
        if isinstance(node, list):
            return [walk(x) for x in node]
        return node

    return walk(data)


@pytest.mark.parametrize(("lang", "src"), TRANSLATED_BLUEPRINTS, ids=lambda x: x if isinstance(x, str) else x.name)
def test_translated_blueprints_exist_and_keep_the_logic(lang, src):
    target = BP_DIR / lang / src.name
    assert target.is_file(), f"{lang}/{src.name} manquant"
    source, translated = _load_blueprint(src), _load_blueprint(target)
    assert _normalise_for_logic(source) == _normalise_for_logic(translated), f"{lang}/{src.name} : logique différente de la source"
    bp = translated["blueprint"]
    assert bp["source_url"].endswith(f"/nuki_accesxa/{lang}/{src.name}")
    raw = target.read_text(encoding="utf-8")
    used = set(re.findall(r"!input (\w+)", raw))
    assert used <= set(bp["input"])
    assert not re.search(r"\b\d{6}\b\s*$", raw, re.M) and "ghp_" not in raw


@pytest.mark.parametrize(("lang", "src"), TRANSLATED_BLUEPRINTS, ids=lambda x: x if isinstance(x, str) else x.name)
def test_translated_blueprints_are_in_their_language(lang, src):
    target = BP_DIR / lang / src.name
    source, translated = _load_blueprint(src), _load_blueprint(target)
    sbp, bp = source["blueprint"], translated["blueprint"]
    assert " / " not in bp["name"], "nom dans une seule langue attendu"
    index = [i for i, t in enumerate(BP_TAGS["fr_en"]) if t in sbp["name"]]
    assert len(index) == 1 and BP_TAGS[lang][index[0]] in bp["name"], bp["name"]
    assert len([p for p in re.split(r"\n+", bp["description"]) if p.strip()]) == 1, "description dans une seule langue"
    language = bp["input"]["language"]
    options = [o["value"] for o in language["selector"]["select"]["options"]]
    assert options == ["fr", "en", "de", "it", "nl"] and language["default"] == lang
    for key, spec in bp["input"].items():
        assert " / " not in spec["name"], f"{key} : nom dans une seule langue attendu"
    for key, spec in bp["input"].items():
        src_opts = sbp["input"][key].get("selector", {}).get("select", {}).get("options", [])
        opts = spec.get("selector", {}).get("select", {}).get("options", [])
        if key != "language":
            for a, b in zip(src_opts, opts):
                assert " / " not in b["label"] and a["label"] != b["label"], (key, b["label"])
    # Les textes de notification de la langue cible et le français / anglais d'origine sont présents.
    raw = target.read_text(encoding="utf-8")
    assert f"language == '{lang}'" in raw
    assert "language == 'en'" in raw and "{% else %}" in raw


def test_translated_blueprint_folders_match_the_source_list():
    expected = sorted(p.name for p in BLUEPRINTS)
    assert len(expected) == 15
    for lang in BP_LANGS:
        assert sorted(p.name for p in (BP_DIR / lang).glob("*.yaml")) == expected, lang
    assert sorted(p.name for p in BP_DIR.iterdir() if p.is_dir()) == sorted(BP_LANGS)


@pytest.mark.parametrize(("lang", "src"), TRANSLATED_BLUEPRINTS, ids=lambda x: x if isinstance(x, str) else x.name)
def test_translated_blueprint_templates_compile_and_render(lang, src):
    jinja2 = pytest.importorskip("jinja2")
    env = jinja2.Environment()
    data = _load_blueprint(BP_DIR / lang / src.name)

    def walk(x):
        if isinstance(x, str):
            if "{%" in x or "{{" in x:
                yield x
        elif isinstance(x, dict):
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)

    for template in walk({k: v for k, v in data.items() if k != "blueprint"}):
        env.parse(template)


@pytest.mark.parametrize("lang", BP_LANGS)
def test_language_readmes_import_the_translated_blueprints(lang):
    text = _read(f"README.{lang}.md")
    links = re.findall(r"blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2F([^)\s]+)", text)
    assert len(links) == 15
    assert all(link.startswith(f"{lang}%2F") for link in links), links
    for link in links:
        assert (BP_DIR / lang / link.split("%2F")[1]).is_file(), link
    assert sorted(link.split("%2F")[1] for link in links) == sorted(p.name for p in BLUEPRINTS), f"les 15 blueprints ont un bouton d'import : {lang}"
    assert f"blueprints/automation/nuki_accesxa/{lang}/" in text


def test_french_and_english_readmes_keep_bilingual_blueprint_links():
    for rel in ("README.md", "README.en.md"):
        links = re.findall(r"blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2F([^)\s]+)", _read(rel))
        assert len(links) == 15 and not any("%2F" in link for link in links), rel
        assert sorted(links) == sorted(p.name for p in BLUEPRINTS), f"les 15 blueprints ont un bouton d'import : {rel}"
