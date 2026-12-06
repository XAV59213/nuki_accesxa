# Contribuer à Nuki Accès XA

**🇫🇷 Français** · [🇬🇧 English](#contributing-to-nuki-accès-xa)

Merci de votre intérêt. Les tickets et demandes de fusion sont rédigés en français ou en anglais.

## Avant d'ouvrir un ticket
- Consultez la FAQ et la section **Dépannage** du [README](README.md).
- Pour une question d'usage, le [Forum Domotique](https://forumdomotique.com/) est plus adapté qu'un ticket.
- **N'écrivez jamais** dans un ticket : jeton d'API Nuki, codes PIN, noms de personnes, adresses réelles,
  identifiants de serrure. Utilisez le téléchargement de diagnostics de l'intégration (valeurs masquées).

## Environnement de développement
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
python -m pyflakes custom_components tests
python -m pytest -q
for f in custom_components/nuki_accesxa/frontend/*.js; do node --check "$f"; done

# Banc Home Assistant complet (vrai hass, serveur Nuki simulé) :
pip install -r requirements_test_ha.txt && python -m pytest tests_ha -q
```
Les tests couvrent les modules purs (`codes`, `ical`, `rotation`, `profiles`, `activity`, `authz`, `location`,
`nuki_map`, `lockcfg`), le client API contre un faux serveur local et la cohérence du paquet. **Aucun test n'appelle
la vraie API Nuki** : ne jamais écrire de test qui verrouille, déverrouille ou crée un code sur une vraie serrure.

## Règles du projet
- Noms des codes Nuki : `NA-<TYPE>-<8 hex>`, jamais de nom de personne ; le libellé reste dans Home Assistant.
- Aucune donnée réelle dans le dépôt (adresse, coordonnées, identifiants, noms) : uniquement des exemples.
- Pas de PIN ni de jeton dans les logs, attributs, diagnostics ou tests.
- Toute chaîne visible passe par `strings.json` puis `translations/en.json` et `fr.json` (le test de cohérence échoue
  sinon). `strings.json` est la source anglaise.
- Nouvelle fonction de l'API Nuki : l'ajouter à `docs/API_COVERAGE.md` et `docs/API_COVERAGE.en.md`.
- Langues : français et anglais **à parité** (`tests/test_i18n.py` vérifie traductions, cartes, blueprints, notifications
  et documentation) ; un texte visible ne se code jamais en dur.
- Typage : le code vise `mypy --strict` (`mypy.ini`), pas encore vérifié en CI.

## Demande de fusion
Une fonction ou un correctif par demande, avec ses tests, `CHANGELOG.md` à jour et le modèle de description rempli.

---

## Contributing to Nuki Accès XA

**🇬🇧 English** · [🇫🇷 Français](#contribuer-à-nuki-accès-xa)

Thanks for your interest. Issues and pull requests may be written in French or English.

### Before opening an issue
- Check the FAQ and the **Troubleshooting** section of the [README](README.en.md).
- For a usage question, the [Forum Domotique](https://forumdomotique.com/) is a better place than an issue.
- **Never write** in an issue: Nuki API token, PIN codes, people's names, real addresses, lock identifiers. Use the
  integration's diagnostics download (masked values).

### Development environment
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
python -m pyflakes custom_components tests
python -m pytest -q
for f in custom_components/nuki_accesxa/frontend/*.js; do node --check "$f"; done

# Full Home Assistant test bench (real hass, simulated Nuki server):
pip install -r requirements_test_ha.txt && python -m pytest tests_ha -q
```
The tests cover the pure modules (`codes`, `ical`, `rotation`, `profiles`, `activity`, `authz`, `location`, `nuki_map`,
`lockcfg`), the API client against a local fake server and the consistency of the package. **No test calls the real Nuki
API**: never write a test that locks, unlocks or creates a code on a real lock.

### Project rules
- Nuki code names: `NA-<TYPE>-<8 hex>`, never a person's name; the label stays in Home Assistant.
- No real data in the repository (address, coordinates, identifiers, names): examples only.
- No PIN or token in logs, attributes, diagnostics or tests.
- Every visible string goes through `strings.json`, then `translations/en.json` and `fr.json` (the consistency test fails
  otherwise). `strings.json` is the English source.
- Languages: French and English **at parity** (`tests/test_i18n.py` checks translations, cards, blueprints, notifications
  and documentation); visible text is never hardcoded.
- New Nuki API feature: add it to `docs/API_COVERAGE.md` and `docs/API_COVERAGE.en.md`.
- Typing: the code targets `mypy --strict` (`mypy.ini`), not yet checked in CI.

### Pull request
One feature or fix per pull request, with its tests, an up-to-date `CHANGELOG.md` and the description template filled in.
