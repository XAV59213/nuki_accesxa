## Description

<!-- Que change cette PR et pourquoi ? Lien vers le ticket : #… -->

## Type de changement

- [ ] Correctif
- [ ] Nouvelle fonctionnalité
- [ ] Documentation / traductions
- [ ] Maintenance (CI, dépendances)

## Liste de contrôle

- [ ] `python -m pytest -q` passe et `python -m pyflakes custom_components tests` est propre
- [ ] `node --check` passe sur les cartes modifiées
- [ ] Les textes visibles sont traduits (`strings.json`, `translations/fr.json`, `translations/en.json`)
- [ ] Aucune donnée réelle : ni jeton, ni PIN, ni identifiant de serrure, ni nom de voyageur, ni URL iCal
- [ ] Les erreurs utilisateur sont des `HomeAssistantError` avec `translation_key`
- [ ] `CHANGELOG.md` mis à jour (et version alignée dans `manifest.json` et `const.py` si nécessaire)
