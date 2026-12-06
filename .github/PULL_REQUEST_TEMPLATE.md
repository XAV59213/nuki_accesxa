## Description / Description

<!-- Que change cette PR et pourquoi ? Lien vers le ticket : #… / What does this PR change and why? Link to the issue: #… -->

## Type de changement / Type of change

- [ ] Correctif / Fix
- [ ] Nouvelle fonctionnalité / New feature
- [ ] Documentation / traductions / Documentation / translations
- [ ] Maintenance (CI, dépendances) / Maintenance (CI, dependencies)

## Liste de contrôle / Checklist

- [ ] `python -m pytest -q` passe et `python -m pyflakes custom_components tests` est propre / passes and `pyflakes` is clean
- [ ] `node --check` passe sur les cartes modifiées / `node --check` passes on the modified cards
- [ ] Les textes visibles sont traduits en français ET en anglais (`strings.json`, `translations/*.json`, cartes, blueprints) / Visible texts are translated in French AND English (`strings.json`, `translations/*.json`, cards, blueprints)
- [ ] Aucune donnée réelle : ni jeton, ni PIN, ni identifiant de serrure, ni nom de voyageur, ni URL iCal / No real data: no token, PIN, lock id, guest name or iCal URL
- [ ] Les erreurs utilisateur sont des `HomeAssistantError` avec `translation_key` / User errors are `HomeAssistantError` with a `translation_key`
- [ ] `CHANGELOG.md` mis à jour / `CHANGELOG.md` updated
