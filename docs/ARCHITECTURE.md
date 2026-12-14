# Nuki Accès XA — Architecture (v0.13)

*Document technique en français — pour l'utilisation, voir le [README en anglais](../README.en.md). Technical document in French; see the [English README](../README.en.md) for usage.*

> Intégration personnalisée pour Home Assistant (@XAV59213). Domaine `nuki_accesxa`, licence MIT.
> Voir aussi `docs/RESEARCH.md` (étude de l'existant, vérification de l'API Nuki Web) et `docs/API_COVERAGE.md`.

## 0. Version de Home Assistant visée

| | |
|---|---|
| **Minimum** | **2026.8.0** (`hacs.json`, comme les autres dépôts de l'auteur) |
| **Conçu pour** | **2026.12** (dernière version stable à la date de rédaction, 05/12/2026) |

Ce qui dépend de la version :
- `UpdateFailedUnreachable` (2026.12) : importé avec repli sur `UpdateFailed` sur les versions plus anciennes.
- `ir.async_create_issue(..., config_entry_id=...)` (2026.11) : repli sans `config_entry_id` (`TypeError`) avant.
- `DeviceInfo` devenu une dataclass (2026.11) : l'intégration le construit **avec ses champs** (aucune clé de type dict) ; ce code fonctionne avant et après.
- Images de marque locales (`brand/`, 2026.3).
- Rechargement des options par `OptionsFlowWithReload` (aucun écouteur de mise à jour : l'ancien schéma est déprécié
  depuis 2026.6 et devient une erreur en 2026.12).
- Python 3.13 (alias `type NukiConfigEntry = ConfigEntry[NukiRuntimeData]`, génériques PEP 695).

**Audit de préparation aux versions futures de Home Assistant** (6 décembre 2026, d'après les billets de
developers.home-assistant.io 2026.x) :
- `voluptuous` est remplacé par **Probatio** à partir de 2026.9 ; l'alias `import voluptuous` continue de fonctionner, et
  l'intégration n'emploie aucune API retirée.
- `device_registry.async_get_device` est déprécié en 2026.10 : **l'intégration ne l'appelle pas** (seuls des tests l'utilisaient ;
  ils passent maintenant par `async_get_device_by_identifier` quand elle existe).
- Les fonctions de configuration peuvent encore renvoyer un booléen pour une intégration personnalisée ;
  `async_unload_platforms_or_raise` (2026.11) n'est pas utilisée pour rester compatible avec le minimum.
- Manifeste : `categories` (2026.11) est ignorée avant ; les valeurs inconnues feraient échouer l'action HACS, d'où une seule
  valeur du catalogue. `connectivity` n'est pas déclaré.
- Services : tous enregistrés par `async_register_admin_service` (réservés aux administrateurs) ; réponses de service
  facultatives (`SupportsResponse.OPTIONAL`).

**Banc de test** : modules purs (386 tests, `tests/`) et vrai Home Assistant (`tests_ha/`, CI : 2026.2 sur Python 3.13,
dernière stable sur Python 3.14, bêta non bloquante). Vérifiés à la main sur 2026.2.3 et 2026.10.4 ; 2026.11 et 2026.12 ne
sont pas encore couverts par le plugin de test publié. `quality_scale.yaml` est une auto-évaluation, pas une certification.

## 1. Bonnes pratiques appliquées

| Pratique | Mise en œuvre | Référence |
|---|---|---|
| `runtime_data` typé | `data.py` : `NukiRuntimeData(main, locks)` et `NukiConfigEntry` | [blog 2024-04-30](https://developers.home-assistant.io/blog/2024/04/30/store-runtime-data-inside-config-entry/) |
| `async_forward_entry_setups` | `__init__.py`, plateformes `binary_sensor`, `calendar`, `lock`, `sensor`, `switch` | [blog 2024-06-12](https://developers.home-assistant.io/blog/2024/06/12/async_forward_entry_setups/) |
| Coordinateur avec `config_entry` | `coordinator.py` (réservations, codes, profils) et `lock_coordinator.py` (état, journal) ; `_async_setup` | [blog 2024-08-05](https://developers.home-assistant.io/blog/2024/08/05/coordinator_async_setup/) |
| `has_entity_name` + `translation_key` | `entity.py`, toutes les entités ; noms dans `strings.json` | [blog 2023-06-28](https://developers.home-assistant.io/blog/2023/06/28/entity-name-changes/), [2024-01-19](https://developers.home-assistant.io/blog/2024/01/19/entity-translations-placeholders/) |
| `entity_category` | configuration, firmware, matériel : `diagnostic` | |
| Icônes traduites | `icons.json` (entités, états, services) | [blog 2024-01-19](https://developers.home-assistant.io/blog/2024/01/19/icon-translations/) |
| Exceptions traduites | `HomeAssistantError(translation_domain, translation_key, placeholders)`, `ConfigEntryAuthFailed`, `UpdateFailed` | [blog 2024-03-15](https://developers.home-assistant.io/blog/2024/03/15/exception-translations/), [2023-11-30](https://developers.home-assistant.io/blog/2023/11/30/service-exceptions-and-translations/) |
| Reauth et reconfigure | `config_flow.py` : `_token_step` commun, `async_update_reload_and_abort` | [blog 2024-03-21](https://developers.home-assistant.io/blog/2024/03/21/config-entry-reconfigure-step/), [2024-04-25](https://developers.home-assistant.io/blog/2024/04/25/always-reload-after-successful-reauth-flow/), [2024-10-21](https://developers.home-assistant.io/blog/2024/10/21/reauth-reconfigure-helpers/) |
| Options sans `config_entry` explicite | `OptionsFlowWithReload` (propriété `self.config_entry`) | [blog 2024-11-12](https://developers.home-assistant.io/blog/2024/11/12/options-flow/), [2026-05-07](https://developers.home-assistant.io/blog/2026/05/07/config-entry-listener-together-with-reloading-methods/) |
| `step_id` toujours passé | tous les `async_show_form` / `async_show_menu` | [blog 2026-10-23](https://developers.home-assistant.io/blog/2026/10/23/flow-results-require-step-id/) |
| Diagnostics masqués | `diagnostics.py` (`async_redact_data`) | |
| Réparations liées à l'entrée, **réparables** | `repairs.py` (`config_entry_id`, `async_create_fix_flow` / `RepairsFlow` pour « calendrier injoignable »), nettoyées à chaque cycle | [blog 2026-10-28](https://developers.home-assistant.io/blog/2026/10/28/issue-registry-refresh/) |
| Bilinguisme fr / en | `strings.json` = `translations/en.json`, `fr.json` ; `messages.py` (notifications) ; dictionnaires des cartes ; `tests/test_i18n.py` | |
| Hygiène du registre | `hygiene.py` (serrures partagées, entités orphelines, correctif de calendrier), module pur testé ; `tests_ha/` (vrai hass) | |
| Journalisation « injoignable » | `UpdateFailedUnreachable` | [blog 2026-11-13](https://developers.home-assistant.io/blog/2026/11/13/update-failed-unreachable/) |
| Services dans `async_setup` | `services.py`, schémas `voluptuous`, `async_register_admin_service`, réponses de service | [Intégration Quality Scale](https://developers.home-assistant.io/blog/2024/11/20/integration-quality-scale/) |
| `DeviceInfo` par champs | `entity.py` | [blog 2026-10-13](https://developers.home-assistant.io/blog/2026/10/13/device-info-class/) |
| Marques locales | `brand/icon.png`, `logo.png`, `dark_logo.png`, `@2x` | [blog 2026-02-24](https://developers.home-assistant.io/blog/2026/02/24/brands-proxy-api/) |
| Marketplace | `manifest.json` : `connectivity: ["cloud"]` ; README avec marqueurs `ha-marketplace:exclude-*` autour de l'installation | [2026-12-03](https://developers.home-assistant.io/blog/2026/12/03/marketplace-connectivity/), [2026-11-25](https://developers.home-assistant.io/blog/2026/11/25/leave-readme-sections-out-of-the-marketplace/) |
| Typage strict | `mypy.ini` (strict) ; code annoté ; **non exécuté** | |
| Quality Scale | `quality_scale.yaml` : cible Silver, suivi Gold | [blog 2024-11-20](https://developers.home-assistant.io/blog/2024/11/20/integration-quality-scale/) |
| CI | `hassfest.yaml`, `validate.yaml` (HACS), `tests.yaml` (pyflakes, `node --check`, pytest) | |

Fonctions de `__init__.py` : elles renvoient encore un booléen (`True`), ce que HA accepte pour les intégrations
personnalisées ([blog 2026-10-23](https://developers.home-assistant.io/blog/2026/10/23/config-entry-methods-return-none/)) ;
le passage à `None` + `async_unload_platforms_or_raise` est prévu quand le minimum sera relevé (cette dernière API est
récente et absente de la version minimale 2026.8.0 : non vérifié).

Écarts connus : pas de tests Home Assistant, pas de création à chaud d'appareils (voir `quality_scale.yaml`),
catégories du Marketplace (`categories`) non renseignées faute de liste de référence vérifiée.

## 2. Types de logement

Le type est choisi **par logement**, dès le début du config flow (et à l'ajout d'un logement dans les options) :

| | Maison principale | Location |
|---|---|---|
| Source de réservations | aucune | calendrier HA (recommandé) et/ou URL iCal |
| Codes voyageurs | non | un code par séjour (`NA-VOY-`) |
| Profils d'accès | oui | oui (ménage entre séjours, gardien…) |
| Emplacement | `zone.home` par défaut | adresse et coordonnées par logement |

Pour des types différents selon la serrure, créer un logement par serrure.

### Maison principale : modules et règles

- `household.py` (pur, sans Home Assistant) : groupes (`family`, `carers`, `friends`, `services`, `other`), créneaux, passages fusionnés (< 10 min),
  présence, visites du jour / de la semaine, visite manquée, passage hors créneau. `household_ha.py` relie ces règles à Home Assistant :
  `household()` (vue de la carte), `access_plan()` (planning des accès), suivi des entités `person`, alertes facultatives.
- **Rattachement** : une maison ne montre que les profils créés chez elle et les accès existants adoptés dont l'autorisation est sur sa
  serrure (`attached_here` : `property_id` explicite, sinon seulement si la serrure n'est utilisée que par cette maison).
- **Présence** : famille = état de l'entité `person` ; les autres = estimation d'après le dernier passage (Nuki ne signale pas la sortie).
- **Séparation des types** : `hygiene.RENTAL_ONLY` / `PRIMARY_ONLY` listent les identifiants uniques propres à chaque type ; au
  chargement et au changement de type, les entités de l'autre type sont retirées du registre. Le modèle de l'appareil indique
  « Maison principale » ou « Location ». Les cartes affichent un badge (maison avec cœur, vert / valise, orange).
- **Données exposées** : `overview.properties[].household` (maison principale seulement) et `nuki_accesxa/access_plan` ; aucune ne contient un
  code (l'œil passe par `reveal_code`, réservé aux administrateurs et soumis à l'option).

### Fonctions de la maison principale (enfants, verrouillage automatique, code temporaire, vacances)

- **Règles pures** dans `homecare.py` (horaires de retour, statut du jour, décision de verrouillage, fenêtres et états des codes temporaires, cibles et phases du mode vacances,
  lots) ; câblage Home Assistant dans `children_ha.py`, `autolock_ha.py`, `tempcodes_ha.py`, `vacation_ha.py` et `notify_ha.py` (notifications, boutons `mobile_app_notification_action`, identifiants
  `NAX|op|logement|arg` validés). Les options sont dans `care_options.py` (menu *Fonctions de la maison principale* du flux d'options).
- **Cycle** : le tick du coordinateur principal exécute, par maison principale et sous `try/except`, la surveillance des enfants, le verrouillage, le balayage des codes temporaires et un pas du mode vacances.
  L'état persistant est dans le stockage de l'intégration (`children`, `autolock`, `temp_codes`, `vacation`) ; rien n'est dans un état ou un attribut d'entité.
- **Codes temporaires** : `NA-TMP-<clé>` chez Nuki (le libellé reste local), fenêtre `allowedFromDate` / `allowedUntilDate`, suppression à l'échéance + 2 min, balayage des orphelins à chaque synchronisation,
  premier usage détecté dans les passages (`async_note_profile_pass`). Le service renvoie le code seulement à un administrateur (`_is_admin_call`) quand l'affichage des codes est autorisé.
- **Mode vacances** : instantané des cibles à l'activation, suspension `enabled=false` (profils : vue effective superposée dans `profiles_of`, accès adoptés : lots de `VACATION_BATCH` limités par le
  garde-fou de 5 modifications par heure), restauration exacte (ce qui était déjà suspendu ne l'est pas rétabli), jamais de suppression, les accès non adoptés ne sont jamais touchés.
- **Verrouillage** : seule l'action `lock` (2) est envoyée, jamais `unlock` ; porte ouverte, présence inconnue, Opener ou serrure non déverrouillée : aucune action.

### Veille de la maison principale (photos, nuit, bilan, batterie)

- **Règles pures** dans `homewatch.py` (plage de nuit et identifiant de nuit, alerte de nuit, porte ouverte trop longtemps, calendrier du bilan, identifiants et purge des photos, enregistrement d'une entrée,
  synthèse des soins, bilan, régression de batterie) ; câblage dans `entries_ha.py` (point d'entrée central `async_note_events`, appelé par `lock_coordinator._update_log` : identification par libellé, dédoublonnage par empreinte,
  photo et alerte), `photos_ha.py` (instantané caméra ou Frigate, stockage, vue authentifiée `/api/nuki_accesxa/photo/<id>`, liens signés, balayage), `night_ha.py`, `report_ha.py` et `battery_ha.py`.
  Options dans `care_options.py` (étapes *photo*, *nuit*, *bilan*, *batterie*).
- **Cycle** : le tick par minute exécute `night_ha.async_night_tick`, `report_ha.async_report_tick` et `photos_ha.async_sweep` ; le relevé de batterie se fait à chaque lecture de la serrure. État persistant :
  `entries`, `night`, `battery`, `report`, `watch_log` (étiquettes seulement : jamais de code, de nom Nuki ni d'identifiant de serrure complet).
- **Photos** : fichiers `<id>.jpg` écrits par l'exécuteur (fichier temporaire puis remplacement), dossier privé (jamais `/config/www`), vue `requires_auth` avec en-têtes `private, no-store`, `nosniff`, CSP stricte ;
  liens signés (`async_sign_path`) de 24 h dans les notifications et de 60 min dans les réponses WebSocket (administrateurs). `camera` et `image` sont importés à la demande (`after_dependencies`).
- **Nuit** : seule l'action `lock` (2) est envoyée, jamais `unlock` ; alerte critique si la porte reste ouverte ; une exécution par nuit (`last_start`).
- **Batterie** : points `[date, %]` (120 jours, 700 points au plus), régression sur 30 à 90 jours, remontée de 10 points = changement de pile ; le Keypad n'a que l'indicateur critique.

## 3. Modèle de données

```
ConfigEntry
 ├─ data    : {token}
 └─ options : {prefix, notify_service, scan_interval_minutes, activity_interval_minutes, arrival_interval_minutes,
               occupied_mode, enable_lock_entity, show_auth_names,
               properties: [ {id, name, residence_type: primary|rental, smartlock_ids[],
                              calendar_entities[], ical_urls[], checkin_time, checkout_time,
                              margin_before_min, margin_after_min, create_days_before,
                              address?, location?{latitude, longitude},
                              profiles: [ {id, kind, label, weekdays[], time_from, time_until,
                                           date_from?, date_to?, enabled, notify, calendar_entity?,
                                           members[]?, notify_member} ] } ]}

Store HA (.storage/nuki_accesxa.<entry_id>)
   codes            : { "<logement>:<clé>": code }       ← retenu AVANT l'appel API (reprise après crash)
   pending          : { "<serrure>:<nom>": horodatage }   ← créations non encore visibles (anti-doublon, TTL 10 min)
   arrived/departed : [ "<logement>:<clé>" ]              ← anti-doublon d'événements
   real_arrivals    : { "<logement>:<clé>": date }        ← première ouverture par le code du séjour
   checked_out      : { "<logement>:<clé>": {at, end} } ← départs anticipés (code jamais recréé)
   log_cursors      : { "<serrure>": curseur }            ← journal Nuki
   profile_last     : { "<logement>:<clé>": date }        ← dernier passage
   profile_history  : [ {date, property_id, profile_id, key, kind, member, action} ]  ← 200 max
```

**Noms des codes Nuki** : `NA-<TYPE>-<8 hex>` (≤ 32 caractères). TYPE : `VOY` voyageur, `MEN` ménage, `MED` médecin,
`INF` infirmière, `GAR` gardien, `AMI` amis, `FAM` famille, `PER` personnalisé. L'ancien format voyageur `NA-<8 hex>`
est toujours reconnu. La clé d'un profil est son identifiant (`secrets.token_hex(4)`) ; pour un profil Famille,
`sha256(profile_id \0 person)[:8]` (un code par membre). **Aucun libellé, nom de personne ou adresse ne part chez Nuki** :
ils restent dans les options et le Store de Home Assistant.

`codes.parse_managed_name` ne renvoie une clé que pour les **codes voyageurs** : le nettoyage des orphelins voyageurs
ne peut donc jamais supprimer un code de profil. Les profils sont planifiés séparément (`profiles.plan_profiles`)
avec l'ensemble des clés connues de **tous** les logements.

## 4. Cycle de synchronisation (par logement et par serrure)

1. Lecture des réservations (calendrier HA et/ou iCal) ; flux injoignable → **aucune écriture** pour ce logement.
2. Lecture `GET /smartlock/{id}/auth` : seuls les codes `NA-…` de type 13 sont gérés, **les autres ne sont jamais touchés**.
3. **Codes voyageurs** (`rotation.build_plan`, pur) : création à J-x (défaut 2) de `[arrivée − marge ; départ + marge]`,
   mise à jour si les dates changent de plus de 2 min, suppression au départ, à l'annulation, ou si orphelin.
4. **Profils** (`profiles.plan_profiles`, pur) : pour chaque emplacement (profil ou membre) :
   - *créer* quand le profil est actif et dans la fenêtre (J-`create_days` avant `date_from`) ;
   - *mettre à jour* jours / horaires / dates / `enabled` (`_diff`, tolérance 2 min) ;
   - *suspendre* : `enabled=false` sur le code existant (PIN conservé) ; un profil suspendu sans code n'est pas créé
     (`SmartlockAuthCreate` n'a pas de champ `enabled`) ;
   - *supprimer* à l'expiration (`date_to`), pour un code orphelin ou dupliqué, hors fenêtre (`not_due`), sans
     événement de calendrier (`no_window`) ;
   - *reconstruire* (supprimer puis recréer, même PIN) quand une date doit être retirée (l'API ne sait pas effacer une date) ;
   - profil piloté par un calendrier : fenêtre = événement en cours ou prochain (`calendar.get_events`), tous jours,
     toute la journée ; événements « jour entier » → jour de début à fin (exclusive).
5. **Limite** : seuil logiciel **190** codes Keypad (limite matérielle 200), compté sur tous les codes ; au-delà, les
   créations sont différées (le plus proche d'abord) et une réparation `code_limit` est levée.
6. **Garde-fou anti-suppression massive** pour les codes voyageurs.
7. Exécution séquentielle (pause de 0,5 s), attente de propagation (`async_wait_for_auth`, ≈ 16,5 s observé pour un PUT),
   marqueur `pending` pour éviter un doublon au cycle suivant, 429 → backoff.

Un tick local à la minute déclenche les événements d'arrivée et de départ sans appeler l'API.

## 5. Activité, passages et arrivée réelle

`lock_coordinator` lit le journal Nuki (5 min, 1 min autour d'une arrivée). Chaque entrée est classée
(`activity.classify`) : `managed_code` (voyageur), `profile_code` (profil), `keypad_code`, `app`, `fob`, `keypad_nfc`…
- Premier déverrouillage réussi par le code d'un séjour → `nuki_accesxa_guest_arrived`.
- Déverrouillage réussi (`unlock`, `unlatch`, `lock_n_go*`) par le code d'un profil → `async_note_profile_pass` :
  dernier passage, historique local, événement `nuki_accesxa_profile_access`, notification, et notification du membre
  sur son téléphone pour un profil Famille. Au premier démarrage, le journal est lu **sans** événement ni notification.

## 6. Emplacement et messages d'accueil

`location.py` (pur) construit `{address, latitude, longitude, links{google_maps, waze, apple_maps}}` : coordonnées de
préférence, sinon recherche par adresse. Une résidence principale sans adresse ni coordonnées utilise `zone.home` ;
une location sans emplacement n'en expose pas. Le bloc est présent dans `get_access_info`, `get_code` (service) et dans les événements
`arrival`, `departure`, `guest_arrived`, `code_created`, `profile_access` (jamais le code).

## 7. Entités et services

- Par logement : `calendar`, `sensor` (occupation, prochaine arrivée, arrivée réelle, séjour en cours, état du séjour (`stay_state.py`), codes Keypad),
  `binary_sensor` (occupé), et pour chaque profil un `sensor` de statut et un `switch` d'activation.
- Par serrure : capteurs d'état (serrure, porte, batterie, mode, serveur, firmware, matériel, dernière activité,
  configuration, autorisations), capteurs binaires (en ligne, batterie, Keypad, charge, porte), `lock` optionnel.
- Services (`services.yaml`, dont `acknowledge_door_open`, `regenerate_cleaner_code`, `skip_cleaner_code`, `render_welcome_message`, `retry_temporary_code`) ; écriture et lecture de codes réservées aux administrateurs.
- WebSocket (cartes) : `nuki_accesxa/overview`, `stays`, `profile_slots`, `get_code` (administrateur).

## 7 bis. Porte restée ouverte, code ménage, message d'accueil, codes temporaires (0.13)

- **Porte restée ouverte** (`doorwatch.py` pur, `doorwatch_ha.py`) : état de la porte lu dans le coordinateur de serrure ;
  délai par maison, rappels (maximum configurable), acquittement / report, niveau « renforcé » (nuit, tout le monde parti,
  vacances, location vide). Entités : `binary_sensor` *Porte restée ouverte*, `sensor` *Dernière ouverture de la porte*,
  boutons Acquitter / Reporter ; événement `nuki_accesxa_door_left_open`. Jamais de verrouillage automatique.
- **Code ménage par séjour** (`housekeeping.py` pur : planification ; `housekeeping_ha.py` : écritures) : un code `…MSJ-<clé>`
  par départ, valable de (départ + décalage) à (prochaine arrivée − marge) ou d'une durée par défaut ; limite souple de 190 codes,
  5 écritures Nuki par heure (garde-fou horaire, les écritures en surplus sont reportées), exécuté dans la synchronisation en
  arrière-plan de la 0.12.1 (la première actualisation reste en lecture seule). Actions `regenerate_cleaner_code` et
  `skip_cleaner_code` ; capteurs *Code ménage actif* et *Prochain ménage* ; événement `nuki_accesxa_cleaner_code` (sans code).
- **Message d'accueil** (`welcome.py` / `welcome_texts.py` purs, `welcome_ha.py`) : modèle par logement rendu à la demande
  (`render_welcome_message`, réponse de service) ; le code n'est lu chez Nuki que si un administrateur le demande, n'est ni stocké
  ni journalisé et n'apparaît pas dans la notification persistante (réservée aux administrateurs en pratique, visible de tous
  les utilisateurs de l'interface : elle ne contient donc jamais le code). Rien n'est envoyé au voyageur.
- **Codes temporaires — cohérence avec Nuki** (`tempcodes_ha.py`) : un code n'est « actif » que s'il est **vérifié** chez Nuki
  (`verified_at` posé après création confirmée) ; sinon *En attente* (fenêtre de 180 s) puis *Erreur : non créé sur Nuki*.
  Création : refus sans serrure, annulation complète et erreur `temp_not_synced` si l'autorisation n'apparaît pas ;
  relevé en lecture seule à chaque cycle (`coordinator._temp_seen`) ; réparation `tempsync_<clé>` ; action `retry_temporary_code`
  (refusée avant 5 minutes) ; `remoteAllowed: false` dans la requête.

## 8. Cartes Lovelace

Trois composants web sans dépendance (JS pur, shadow DOM, variables de thème HA, fr/en, éditeur visuel `ha-form`),
servis depuis `custom_components/nuki_accesxa/frontend` par `StaticPathConfig` et chargés par `add_extra_js_url`
(`?v=<version>` pour le cache) :
`nuki-accesxa-card` (serrure, séjour, intervenants, carte repliable), `nuki-accesxa-calendar-card`
(séjours en bandes, créneaux des profils hachurés), `nuki-accesxa-map-card`.
`nuki-accesxa-history-card` (passages) et `nuki-accesxa-overview-card` (tous les logements + onglet Statut : WebSocket
`overview`, `stays`, `profile_slots` et `status`, bouton « Synchroniser maintenant » = action `refresh` seule).
`nuki-accesxa-map-lib.js` charge **Leaflet 1.9.4 à la demande** depuis le dossier embarqué `frontend/leaflet/` (même chemin statique que les cartes, URL relative au script, aucun CDN), tuiles OpenStreetMap ;
`ha-map` est interne à Home Assistant et ne sait pas afficher de repères arbitraires (logements). Sans réseau : liste
des coordonnées et liens. Les positions des membres viennent de `hass.states[person]`.

## 9. Sécurité

Voir `SECURITY.md`. Aucun PIN ni jeton dans les journaux, attributs, événements, diagnostics ou tests ; aucun nom de
personne chez Nuki ; adresse, coordonnées, libellés et personnes masqués dans les diagnostics ; le PIN n'est lu qu'à la
demande par un administrateur (action `reveal_code`, lecture fraîche chez Nuki, refusée sans utilisateur administrateur,
désactivable par l'option « Autoriser l'affichage des codes »), jamais dans un état, un attribut, un événement, un journal
ou les diagnostics (testé dans `tests_ha/test_ha_reveal.py`) ; l'entité `lock` est facultative (portée `smartlock.action`).

## 10. Structure du dépôt

`custom_components/nuki_accesxa/` : `__init__`, `config_flow`, `coordinator`, `lock_coordinator`, `api`, `services`,
`websocket`, `reservations` (lecture des calendriers et iCal, partagée avec l'assistant d'import), `preview` (aperçu des
séjours, dates seulement), `status` (page Statut), `apistats` (compteurs d'appels), `frontend` (+ `frontend/*.js`), `diagnostics`, `repairs`, `entity`, `data`, `const`, plateformes ; modules
purs testés : `codes`, `ical`, `rotation`, `profiles`, `activity`, `authz`, `location`, `nuki_map`, `lockcfg`, `household`, `homecare`, `homewatch`.
`tests/` : pytest (modules purs, client API contre un faux serveur, cohérence du paquet). `tests_ha/` : vrai Home Assistant
(flux, réauthentification, notifications et événements avec un faux calendrier, WebSocket, appareils périmés, révélation des codes).

## 11. Feuille de route
- Couverture à 95 % (74 % mesurés) et `mypy --strict` en CI.
- Création à chaud des entités (nouveau profil sans rechargement).
- Soumission à la liste par défaut de HACS : voir [HACS_DEFAULT_SUBMISSION.md](HACS_DEFAULT_SUBMISSION.md).
- Webhooks Nuki (API avancée), Opener.
