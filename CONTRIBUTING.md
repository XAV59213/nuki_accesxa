# Contribuer à Nuki Accès XA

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
- Nouvelle fonction de l'API Nuki : l'ajouter à `docs/API_COVERAGE.md`.
- Typage : le code vise `mypy --strict` (`mypy.ini`), pas encore vérifié en CI.

## Demande de fusion
Une fonction ou un correctif par demande, avec ses tests, `CHANGELOG.md` à jour et le modèle de description rempli.
