# Nuki Accès XA — Architecture (v0.1)

> Intégration HACS pour Home Assistant (@XAV59213). Domaine : `nuki_accesxa`. Licence MIT. Voir aussi `docs/RESEARCH.md` (étude de l'existant et vérification de l'API Nuki Web).

## 1. Objectif et périmètre

**Problème** : pour des logements en location équipés de Nuki Smart Lock Pro 5 + Keypad 2 NFC, créer automatiquement un code Keypad par séjour, le supprimer au départ, et suivre l'occupation, sans dépasser la limite de **200 codes Keypad** par serrure.

**Dans la v0.1**
- API Nuki Web uniquement (jeton Bearer) — Matter ne gère pas les codes.
- Sources de calendrier par logement : **calendrier Home Assistant** (entité `calendar.*`, source recommandée et proposée en premier dans le config flow) et, en option, une ou plusieurs **URL iCal** (Airbnb, Booking, autres).
- Multi-logements ; un logement = 1..n serrures (même code sur toutes ses serrures).
- Cycle de vie du code : création à J-x, mise à jour si les dates changent, suppression au départ, nettoyage des orphelins, garde-fou 200.
- Entités : calendar, sensors, binary_sensor ; événements `nuki_accesxa_arrival` / `nuki_accesxa_departure` ; services ; notifications.
- Polling (15 min par défaut) + tick local à la minute pour les transitions arrivée/départ.

**Hors v0.1** (cf. feuille de route) : webhooks Nuki, détection de l'arrivée réelle par le log, envoi automatique du code au voyageur, carte Lovelace, codes par empreinte, Opener, API OAuth2.

**Cohabitation** : Nuki Accès XA ne crée **aucune entité lock/unlock** ; l'utilisateur garde Matter, `nuki_pro` ou `nuki_ng` pour piloter la serrure.

## 2. Config flow

1. **Jeton API Nuki Web** (web.nuki.io → API ; portées : `smartlock`, `smartlock.auth`, `smartlock.log`). Validation par `GET /smartlock` (401 → `invalid_auth`). Unique entrée de configuration (`unique_id = nuki_accesxa`). Réauth si 401 plus tard.
2. **Logement** (répétable, menu « ajouter un autre / terminer ») :
   - nom (→ `id` stable = slug) ;
   - serrures (liste issue de l'API, multi-sélection) ;
   - sources : **calendrier Home Assistant** (recommandé, sélecteur d'entité `calendar.*`) et/ou URL iCal (optionnel) ; au moins une ;
   - **heure d'arrivée / de départ par défaut** (défaut 16:00 / 10:00) appliquées aux événements « jour entier » (calendrier HA ou flux iCal) ;
   - **marge avant / après** (min, défaut 30/30) : élargit la validité du code ;
   - **créer le code N jours avant** (défaut 2).
3. **Options** (menu) : ajouter / modifier / supprimer un logement ; réglages généraux (préfixe des codes gérés `NA-`, choisi pour coller à Nuki Accès XA, à la place de `NL-`, service de notification, fréquence de polling).

Un événement du calendrier HA devient un séjour : le titre (`summary`) sert uniquement en interne (il n'est pas exposé dans les entités Nuki Accès XA) ; le début et la fin définissent la fenêtre du séjour ; un événement « jour entier » reçoit les heures d'arrivée et de départ par défaut. Les URL iCal restent une source secondaire (traitées comme des secrets, car elles contiennent souvent un jeton).

Le jeton est dans `entry.data` (stockage privé HA, masqué dans l'UI par un champ mot de passe) ; les logements dans `entry.options`. Les URL iCal sont traitées comme des secrets (elles contiennent un jeton).

## 3. Modèle de données

```
ConfigEntry
 ├─ data    : {token}
 └─ options : {prefix, notify_service, scan_interval_minutes,
               properties: [ {id, name, smartlock_ids[], ical_urls[], calendar_entities[],
                              checkin_time, checkout_time, margin_before_min, margin_after_min,
                              create_days_before, ignore_patterns?} ]}

Reservation (ical.py)   : uid, start, end (aware), summary, description   [repr sans données perso]
Clé de réservation      : sha256(property_id \0 uid)[:8]  — stable, anonyme
Code Nuki (type 13)     : name = "<prefix><clé>" (ex. NA-3fa9c1d2, ≤ 32 car.), code 6 chiffres,
                          allowedFromDate/UntilDate (UTC), allowedWeekDays=127
Store HA (.storage/nuki_accesxa.<entry_id>) :
   codes   : { "<property_id>:<clé>": code }     ← code retenu AVANT l'appel API (reprise après crash)
   arrived / departed : [ "<property_id>:<clé>" ]  ← anti-doublon d'événements
   init    : bool                                   ← au 1ᵉʳ démarrage, séjours en cours non annoncés
Plan (rotation.py)      : creates[], updates[], deletes[(auth_id, key, raison)], blocked_by_guard[]
```

Le nom du voyageur n'est **jamais** stocké, ni envoyé à Nuki (le nom du code est anonyme), ni exposé dans les attributs. Le code est conservé uniquement dans le Store (pour reproduire le même code entre rafraîchissements et pour le service `get_code`).

## 4. Cycle de vie d'un code

Cycle de synchro par logement et par serrure (toutes les 15 min et sur `nuki_accesxa.refresh`) :

1. **Lecture** des sources → liste de réservations (UID unique ; dates seules → heures par défaut ; événements `Not available/Blocked/indisponible` et `STATUS:CANCELLED` ignorés).
2. **Lecture** `GET /smartlock/{id}/auth` → codes Keypad (`type == 13`). Seuls ceux dont le nom respecte `^<prefix>[0-9a-f]{8}$` sont « gérés » ; **les autres codes (ménage, propriétaire…) ne sont jamais touchés**.
3. **Plan** (`rotation.build_plan`, fonction pure testée) :
   - *Création* quand `now ≥ arrivée − marge_avant − J` et `now < départ + marge_après` ; fenêtre du code = `[arrivée − marge_avant ; départ + marge_après]`.
   - *Mise à jour* (`POST …/auth/{id}`) si les dates du flux changent de plus de 2 min.
   - *Suppression* au départ (`now ≥ fin de fenêtre`, raison `ended`), si la réservation a disparu avant l'échéance (`cancelled`), ou si le code préfixé n'a pas de réservation connue (`orphan`) ; doublons de clé supprimés.
   - *Garde-fou 200* : seuil logiciel **190** (`KEYPAD_CODE_SOFT_LIMIT`), compté sur **tous** les codes Keypad (gérés ou non) *après* suppressions ; créations excédentaires différées (le séjour le plus proche d'abord) + notification persistante.
   - *Garde-fou anti-suppression massive* (`limit_destructive`) : si > 2 suppressions `cancelled/orphan` ET > 50 % des codes gérés (ex. flux vide ou corrompu), elles sont annulées + notification. Les suppressions `ended` restent permises.
   - Flux injoignable (HTTP/DNS) : **aucune écriture** pour ce logement.
4. **Exécution** séquentielle avec pause de 0,5 s (≤ 4 req/s) ; 5xx → 2 retries ; 429 → abandon du cycle, retry au suivant ; 401 → réauth ; 402/426 → erreur explicite « compte Nuki Web à mettre à niveau ».
5. **Asynchronisme Nuki** (confirmé en test réel le 05/12/2026 sur une Smart Lock Pro 5 + Keypad 2) : PUT et DELETE répondent **204 sans corps**. Le code créé n'était **pas** dans `GET …/auth` à 11,4 s et l'était à **16,5 s**. Après DELETE 204, il avait déjà disparu au premier contrôle (~2 s). L'identifiant à utiliser pour DELETE est le champ chaîne `id` (24 hex), **pas** l'entier `authId`. Le coordinateur attend jusqu'à 60 s (pas de 5 s) après chaque écriture ; si le PUT n'est pas encore visible, un marqueur `pending` (TTL 10 min) empêche un doublon au cycle suivant. Keypad 2 : `config.keypad2Paired=true` alors que `config.keypadPaired=false` — les deux champs sont testés. L'API expose le champ `code` (utilisé pour éviter les collisions), jamais journalisé.
6. **Régénération** : service `regenerate_code` supprime le code puis le recrée avec un nouveau code.

**Rotation / limite 200** : codes jamais réutilisés d'un séjour à l'autre ; chaque séjour = 1 création + 1 suppression ; en régime normal une serrure porte 1-3 codes gérés. Un orphelin ne survit pas plus d'un cycle après son échéance.

**Génération du code** (`codes.generate_code`) : CSPRNG (`secrets`), 6 chiffres 1-9, ne commence pas par `12`, rejette codes triviaux (111111, 456789, 123123…), unique parmi tous les codes lus sur les serrures du logement.

## 5. Entités (un appareil par logement)

| Plateforme | Entité | Détail |
|---|---|---|
| `calendar` | Réservations | titre neutre « Séjour », description = clé de réservation ; pas de nom voyageur |
| `sensor` | Occupation | enum `vacant / occupied / arrival_today / departure_today` |
| `sensor` | Prochaine arrivée | timestamp ; attributs : départ, nuits, clé, `code_stored` (jamais le code) |
| `sensor` | Codes Keypad (par serrure) | nombre / limite 200 |
| `binary_sensor` | Occupé | `device_class: occupancy` |

**Événements** (bus HA) : `nuki_accesxa_arrival` (début du séjour), `nuki_accesxa_departure` (fin) ; données : `property_id`, `property_name`, `reservation_key`, `start`, `end`, `nights`. Aucun nom ni code. Anti-doublon via Store.

## 6. Services (`nuki_accesxa.*`)
- `refresh` — resynchronise tout de suite.
- `cleanup_orphans` — passe de suppression uniquement (aucune création/mise à jour).
- `regenerate_code(property_id, reservation_key)` — remplace le code d'une réservation.
- `get_code(property_id, reservation_key)` — **réponse de service uniquement** (`SupportsResponse.ONLY`), pour automatisations envoyant le code au voyageur ; non journalisé.

## 7. Notifications
- Service configurable (`notify.mobile_app_…`) : code créé, arrivée, départ (sans nom, sans code).
- `persistent_notification` : limite de codes atteinte, suppression massive bloquée.
- Prévu : Repairs HA (jeton expiré, compte à mettre à niveau).

## 8. Sécurité
- **Aucun code ni nom de voyageur dans les logs** : les messages d'erreur n'incluent que le type d'exception/statut, jamais le corps de réponse, l'URL iCal ou l'en-tête ; `Reservation.__repr__` masque summary/description.
- Jeton : champ mot de passe, jamais journalisé (test unitaire `test_error_mapping_never_leaks_token`).
- Attributs d'entités : pas de code, pas de nom ; clé de réservation anonyme.
- Le nom du code côté Nuki est anonyme (`NA-xxxxxxxx`) : visible dans l'appli Nuki et les logs Nuki sans donnée personnelle.
- Le code est stocké en clair dans `.storage` (comme les secrets HA) : documenté ; protéger les sauvegardes.
- Diagnostics (à venir) : redaction du jeton, des URL et des codes.
- Principe de moindre privilège : portées `smartlock`, `smartlock.auth`, `smartlock.log` ; pas `smartlock.action`.

## 9. Structure du dépôt
`custom_components/nuki_accesxa/` : `__init__` (setup, services), `config_flow`, `coordinator` (sync, Store, événements), `api` (client aiohttp), `rotation` (plan, pur), `codes` (génération/nommage, pur), `ical` (parsing, pur), `calendar`, `sensor`, `binary_sensor`, `entity`, `services.yaml`, `strings.json`, `translations/{fr,en}.json`. Tests : `tests/` (pytest, modules purs + client API contre serveur aiohttp local).

## 10. Feuille de route
- **v0.1** (squelette actuel) : ci-dessus. *Non testé dans un vrai HA à ce stade* (voir README).
- **v0.2** : état « en attente de confirmation » pour les opérations asynchrones ; détection d'arrivée réelle via `GET …/log` (nom du code → clé) → événement `nuki_accesxa_first_entry` ; Repairs ; diagnostics ; tests HA (`pytest-homeassistant-custom-component`) ; CI (hassfest, HACS action).
- **v0.3** : webhooks Nuki (`DEVICE_LOGS`/`DEVICE_AUTHS`) optionnels si Advanced API disponible ; carte Lovelace ; modèle de message voyageur ; durée de séjour minimale ; check-in/out anticipé/tardif par réservation.
- **v1.0** : export HACS par défaut, documentation complète, éventuelle OAuth2, gestion du Opener, multi-comptes Nuki.
