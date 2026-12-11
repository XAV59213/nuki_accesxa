# Soumission à la liste par défaut de HACS (`hacs/default`)

> 🇬🇧 *Checklist of every HACS default-inclusion requirement for Nuki Accès XA (all met on 2026-12-06, re-verified for 0.14.0) and the
> pull-request text. **Pull request https://github.com/hacs/default/pull/15785 has been open since 6 December 2026** (fork `XAV59213/default`,
> branch `add-nuki_accesxa`), awaiting review. The failing "Require Pull Request labels" check is normal: labels are set by the HACS maintainers.*

Sources : [Include default repositories](https://www.hacs.xyz/docs/publish/include/) et
[Integrations](https://www.hacs.xyz/docs/publish/integration/) (re-lues le 6 décembre 2026, mises à jour après la publication de la 0.14.0 le 11 décembre 2026).

## 1. Contrôles de la revue automatique de HACS

| Contrôle HACS | Exigence | État | Preuve |
|---|---|---|---|
| Dépôt public sur GitHub | public, non archivé | ✅ | `XAV59213/nuki_accesxa`, visibilité PUBLIC, non archivé |
| Ajout comme dépôt personnalisé | l'intégration s'installe déjà ainsi | ✅ | README, « Via HACS » ; release avec `nuki_accesxa.zip` (`zip_release`) |
| Action HACS (sans `ignore`) | passe sans erreur ni exception | ✅ | `.github/workflows/validate.yaml` (`hacs/action@main`, `category: integration`, aucun `ignore`) |
| Action hassfest | présente et au vert | ✅ | `.github/workflows/hassfest.yaml` |
| Release complète (pas seulement un tag) | au moins une, créée après les actions au vert | ✅ | v0.4.0 à v0.14.0 ; la dernière : v0.14.0 (avec `nuki_accesxa.zip`) |
| Un seul dossier dans `custom_components/` | une intégration par dépôt | ✅ | `custom_components/nuki_accesxa/` |
| `manifest.json` | `domain`, `documentation`, `issue_tracker`, `codeowners`, `name`, `version` | ✅ | tous présents (`codeowners: ["@XAV59213"]`), plus `categories` (valeurs reconnues) ; aucune clé inconnue |
| `hacs.json` | au moins un `name` | ✅ | `name`, `zip_release`, `filename`, `homeassistant` (2026.8.0), `hacs` (1.33.0), `render_readme` ; que des clés prises en charge ; pas de `country` (usage mondial) |
| Marque (brand) | dossier `brand/` avec au moins `icon.png` | ✅ | `custom_components/nuki_accesxa/brand/` : `icon`, `logo`, `dark_logo` (+ `@2x`) |
| Conflit de domaine avec le cœur de HA | domaine distinct d'une intégration du cœur | ✅ | `nuki_accesxa` ≠ `nuki` (cœur) ; ne remplace aucune intégration du cœur |
| Licence reconnue par GitHub et approuvée OSI | pas de `NOASSERTION` | ✅ | MIT (`LICENSE`, SPDX `MIT`) |
| Description du dépôt | non vide | ✅ | « Nuki Accès XA — intégration Home Assistant (HACS) : codes Keypad Nuki automatiques pour logements en location » |
| Tickets activés | `has_issues` | ✅ | activés (modèles de tickets fr/en) |
| Sujets (topics) | au moins un | ✅ | `airbnb`, `hacs`, `home-assistant`, `homeassistant-integration`, `location`, `nuki` |
| Propriétaire | l'auteur dépose la PR | ✅ | Xavier (XAV59213) est propriétaire et seul contributeur majeur |
| Intégration alpha/bêta ou surcharge du cœur | refusées | ✅ | non concerné |
| `lint jq` / `lint sorted` | JSON valide, liste triée | à faire au dépôt | insérer `XAV59213/nuki_accesxa` **entre** `XAV59213/jourferier` et `XAV59213/phase_lune` (ordre alphabétique, sans tenir compte de la casse) |

Les contrôles « images » ne s'appliquent qu'aux plugins et aux thèmes.

**Contrôles refaits pour la 0.13.1** (6 décembre 2026) **puis pour la 0.14.0** (11 décembre 2026 : release v0.14.0 publiée après des exécutions HACS, hassfest et tests au vert sur le même commit `4996755`) :

- Dépôt : public, non archivé, licence MIT reconnue, tickets activés, description et 6 sujets présents (lus via l'API GitHub).
  Aucun changement des réglages du dépôt n'a été nécessaire.
- Conflit de nom : aucune entrée `nuki_accesxa` dans `hacs/default` (6 157 dépôts d'intégration relevés). Les Nuki déjà listés
  sont `kewe87/hass_nuki_ng`, `msdevio/nuki_pro`, `ArnyminerZ/ha-nuki-web`, `pickeld/nuki_integration` et
  `koenraadhaedens/nuki-mqtt-events`. Le domaine `nuki_accesxa` n'existe pas dans le cœur de HA.
- Marque : `custom_components/nuki_accesxa/brand/` (`icon.png` obligatoire, plus `logo` et `dark_logo` en `@2x`).
- Actions : HACS (`hacs/action@main`, sans `ignore`), hassfest (sans exception) et tests ; la CI des tests couvre maintenant
  Home Assistant ancienne (Python 3.13), stable (Python 3.14) et bêta (non bloquante).
- Prérequis : HACS ≥ 1.33.0 et Home Assistant ≥ 2026.8.0 (`hacs.json`) ; tests réels sur 2026.2 et 2026.10.

## État de la soumission

- La PR **https://github.com/hacs/default/pull/15785** (« Add XAV59213/nuki_accesxa ») est **ouverte depuis le 6 décembre 2026**
  (17:48, heure de Paris), depuis le fork `XAV59213/default`, branche `add-nuki_accesxa`. Elle **attend la relecture** par les
  mainteneurs de HACS, qui peut prendre des mois. Ne pas demander de relecture (cela fait fermer la PR).
- L'échec du contrôle **« Require Pull Request labels »** est **normal** : les labels sont posés par les mainteneurs de HACS,
  pas par l'auteur de la PR (qui ne peut pas les poser). Les contrôles de forme (JQ, JSON schema, Sorted, Editable PR, Preflight)
  sont passés. Les contrôles de validation (HACS action, Hassfest, Releases, Owner…) sont **ignorés** (« skipping ») tant que
  la PR ne porte pas le label `New default repository`, posé par les mainteneurs ou leur bot.
- Le corps de la PR a été rédigé le 6 décembre 2026 et cite encore la v0.13.0. Les liens vers la dernière release (v0.14.0)
  sont au §3 ci-dessous, si la revue demande une mise à jour. Ce document ne modifie pas la PR.

## 2. Avant de soumettre (à refaire à chaque fois)

1. Publier la release la plus récente **après** que Hassfest, la validation HACS et les tests sont au vert sur `main` (une
   release est nécessaire après chaque série de changements : les liens de la PR doivent pointer sur la dernière).
2. Relever les trois liens (voir §3) et vérifier que l'action HACS n'a **aucun** `ignore`.
3. Depuis le compte personnel de Xavier : *fork* de `hacs/default`, **nouvelle branche depuis `master`**, ajout d'une ligne
   dans le fichier `integration` (ordre alphabétique), PR **modifiable** vers `hacs/default`.
4. Ne demander aucune relecture (cela fait fermer la PR). Les ajouts mettent des mois à être relus.
5. Intégrations Nuki déjà présentes dans la liste : `kewe87/hass_nuki_ng`, `msdevio/nuki_pro`, `ArnyminerZ/ha-nuki-web`,
   `pickeld/nuki_integration`, `koenraadhaedens/nuki-mqtt-events`. Nuki Accès XA est complémentaire (codes Keypad par
   séjour, rotation, occupation) ; on peut le préciser si la revue pose la question.

## 3. Texte de la PR (envoyé le 6 décembre 2026, liens mis à jour pour la v0.14.0)

**Titre** : `Add XAV59213/nuki_accesxa`

**Fichier modifié** : `integration` (une ligne ajoutée, entre `XAV59213/jourferier` et `XAV59213/phase_lune`) :

```json
  "XAV59213/nuki_accesxa",
```

**Corps** (modèle de PR de `hacs/default`, cases cochées après vérification) :

```markdown
## Checklist

- [x] I've read the [publishing documentation](https://hacs.xyz/docs/publish/start).
- [x] I've added the [HACS action](https://hacs.xyz/docs/publish/action) to my repository.
- [x] (For integrations only) I've added the [hassfest action](https://developers.home-assistant.io/blog/2020/04/16/hassfest/) to my repository.
- [x] The actions are passing without any disabled checks in my repository.
- [x] I've added a link to the action run on my repository below in the links section.
- [x] I've created a new release of the repository after the validation actions were run successfully.

## Links

Link to current release: https://github.com/XAV59213/nuki_accesxa/releases/tag/v0.14.0
Link to successful HACS action (without the `ignore` key): https://github.com/XAV59213/nuki_accesxa/actions/runs/48761672081
Link to successful hassfest action (if integration): https://github.com/XAV59213/nuki_accesxa/actions/runs/48761678312
```

> Liens de la v0.14.0 (commit `4996755`, tous au vert, sans `ignore`) : release
> `https://github.com/XAV59213/nuki_accesxa/releases/tag/v0.14.0` (publiée le 11 décembre 2026 à 11:15, heure de Paris), HACS
> `https://github.com/XAV59213/nuki_accesxa/actions/runs/48761672081`, hassfest
> `https://github.com/XAV59213/nuki_accesxa/actions/runs/48761678312`. Tests sur le même commit (push `main`) :
> `https://github.com/XAV59213/nuki_accesxa/actions/runs/48760811214` ; sur le tag :
> `https://github.com/XAV59213/nuki_accesxa/actions/runs/48761900562` ; zip joint par
> `https://github.com/XAV59213/nuki_accesxa/actions/runs/48761839884`. Ne gardez que des liens vers des
> exécutions au vert, sans `ignore`. **Remplacez-les** si une version plus récente est publiée.

**Description libre (optionnelle, en anglais)** :

```markdown
Nuki Accès XA is a Home Assistant integration for rental properties and main residences equipped with Nuki Smart Locks
(Smart Lock Pro 5th gen + Keypad 2 NFC). It creates one Keypad code per stay from a calendar (Airbnb/Booking iCal or any
Home Assistant calendar) for the exact duration of the stay, removes it at departure and rotates codes so the 200-code
Keypad limit is never reached. It also provides access profiles (cleaning, family…), occupancy and arrival/departure events,
Lovelace cards (overview, calendar, map, history), repairs, diagnostics (secrets redacted) and a French/English UI.
It uses the official Nuki Web API only (Matter cannot manage Nuki PIN codes). MIT licensed, no external requirements.
```
