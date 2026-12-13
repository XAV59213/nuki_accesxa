**🇫🇷 Français** · [🇬🇧 English](API_COVERAGE.en.md)

# Couverture de l'API Nuki Web

Source : spécification OpenAPI publiée par Nuki (`https://api.nuki.io`, 104 opérations relevées le 05/12/2026).
Statuts : **✅ utilisé** (service, entité ou cycle de synchronisation), **🔧 client seulement** (méthode présente dans
`api.py`, non exposée), **⛔ volontairement non couvert**.

Les lectures sur une vraie serrure (`GET /smartlock`, `GET /smartlock/{id}/log`, `GET /smartlock/{id}/auth`) ont
été vérifiées en lecture seule. **Aucune écriture (code, verrouillage, déverrouillage, configuration) n'a été
exécutée sur une vraie serrure** : ces appels sont vérifiés contre un faux serveur local (`tests/test_api*.py`).

## Serrures — `smartlock`

| Opération | Statut | Où |
|---|---|---|
| `GET /smartlock` | ✅ | config flow, coordinateur serrures (état, batterie, Keypad 2, détecteur de porte, Fob appairé) |
| `GET /smartlock/{id}` | ✅ | coordinateur serrures, capteurs (dont `state.doorState`, `doorsensorBatteryCritical`, `config.fobPaired`) |
| `POST /smartlock/{id}/action` | ✅ | service `lock_action`, entité `lock` optionnelle, cartes (portée `smartlock.action`) ; **Opener** : service `opener_action`, interrupteurs RTO / mode continu, bouton gâche (actions 1, 2, 3, 6, 7 ; option désactivée par défaut) |
| `POST /smartlock/{id}/action/{lock,unlock}` et variantes `advanced` | ⛔ | `/action` couvre ces cas avec options (`full_lock`, `force`) |
| `POST /smartlock/{id}/sync` | ✅ | service `sync_lock` |
| `POST /smartlock/{id}/config` | ✅ | service `set_lock_config` (champs validés, liste blanche) |
| `POST /smartlock/{id}/advanced/config` | ✅ | service `set_lock_config` (`advanced_config`) |
| `POST /smartlock/{id}/advanced/openerconfig`, `…/smartdoorconfig` | ⛔ | écriture de la configuration avancée Opener / Smart Door non couverte (lecture via `GET /smartlock/{id}`) |
| `POST /smartlock/{id}/web/config`, `POST /bulk-web-config` | ⛔ | configuration Nuki Web, hors périmètre |
| `POST /smartlock/{id}/admin/pin` | ⛔ | donnée sensible, jamais manipulée |
| `POST /smartlock/{id}` , `DELETE /smartlock/{id}` | ⛔ | renommer / supprimer une serrure : hors périmètre |

## Autorisations — `smartlock.auth`

| Opération | Statut | Où |
|---|---|---|
| `GET /smartlock/{id}/auth` | ✅ | cycle de synchro (codes voyageurs et profils), `list_authorizations`, onglet *Autorisations*, capteurs par catégorie, détection d'une **nouvelle autorisation hors intégration** (`nuki_accesxa_unmanaged_auth_created`, identifiants mémorisés, pas d'alerte au premier cycle). Champs lus : `id`, `type`, `name`, `enabled`, `remoteAllowed`, `lockCount`, `lastActiveDate`, `creationDate`, `allowedFromDate`, `allowedUntilDate`, `allowedWeekDays`, `allowedFromTime`, `allowedUntilTime`, `accountUserId`, `fingerprints` (le `code` n'est jamais exposé) |
| `GET /smartlock/{id}/auth/{id}` | ⛔ | la liste suffit |
| `PUT /smartlock/{id}/auth` | ✅ | création des codes Keypad (type 13) : voyageurs, profils, `create_keypad_code`, codes temporaires, **codes ménage** (0.13). Le corps envoie `remoteAllowed: false` (un code Keypad n'a pas à ouvrir à distance). L'appel est **asynchrone** (204, l'autorisation apparaît après ~16 s) : l'intégration relit `GET …/auth` avant de déclarer un code créé et annule sinon |
| `POST /smartlock/{id}/auth/{id}` | ✅ | mise à jour : dates, horaires, jours, `enabled` (suspension), `update_authorization`. **Corps toujours complet** (recommandation Nuki du 1er juin 2026) : `allowedFromDate`, `allowedUntilDate`, `allowedWeekDays`, `allowedFromTime`, `allowedUntilTime` plus `name`, `enabled`, `remoteAllowed`, repris de l'autorisation actuelle (relue si besoin) ; le `code` n'est jamais renvoyé sauf changement demandé ; autorisation introuvable → aucune écriture |
| `DELETE /smartlock/{id}/auth/{id}` | ✅ | suppression (départ, expiration, orphelins), `delete_authorization`. **Vérifiée** : Nuki peut répondre 204 sans appliquer la suppression ; l'intégration relit la liste, garde un compteur d'échecs (nouvel essai après 15 min, 30 min… au plus 24 h, mémorisé dans `.storage`) et ouvre la réparation « Suppression de code non appliquée par Nuki » après 3 échecs, levée dès que l'autorisation a disparu |
| `GET /smartlock/auth/paged` | 🔧 | méthode `async_get_auths_paged` |
| `GET/PUT/POST/DELETE /smartlock/auth` (multi-serrures) | ⛔ | une écriture par serrure suffit et reste plus lisible |
| `PUT /smartlock/auth/advanced`, `POST …/auth/advanced/sharedkey` | ⛔ | clés partagées : hors périmètre |

### Empreintes (Keypad 2)

L'API Nuki Web n'a **pas de ressource « empreinte »** : le Swagger décrit seulement `SmartlockAuth.fingerprints` (type `object`, sans
schéma). Observé le 06/12/2026 en lecture seule : l'objet est porté **uniquement par les autorisations de type 13 (code Keypad)** et associe
l'identifiant de chaque empreinte à son nom. Il n'existe ni liste d'empreintes séparée, ni dernier usage par empreinte, ni activation,
ajout ou suppression d'une empreinte isolée. Une ouverture par empreinte se reconnaît dans le journal (`source` = 2, `state` 225 si
refusée). Un code / une empreinte / un badge refusé porte `state` 224 / 225 / 226 (Swagger) ;
le 06/12/2026, 400 entrées de journal lues en lecture seule ne contenaient aucun refus (tous `state` 0). L'intégration compte donc les empreintes par code Keypad, les affiche et les attribue au journal quand c'est possible.

Observé sur un vrai compte (comptages seulement) : 16 autorisations = 8 de type 0 (comptes de l'appli), 1 de type 2 (télécommande), 1 de
type 5 (accessoire NFC, absent du Swagger), 6 de type 13 dont 4 portent des empreintes (6 empreintes au total) ; `GET /account/user` renvoie 1 utilisateur.
Dans le journal, 30 entrées sur 50 portent un `name` et seulement 1 sur 50 un `authId` : l'attribution se fait donc par `authId` puis, à défaut, par `name`.

Contraintes observées et prises en compte :
- `SmartlockAuthCreate` n'a **pas** de champ `enabled` : un profil suspendu n'est jamais créé ; un profil qui
  devient suspendu reçoit une mise à jour `enabled=false` (le code est conservé pour la reprise).
- `SmartlockAuthUpdate` ne peut pas effacer une date : retirer la date de fin d'un profil supprime puis recrée le code.
- `PUT` et `DELETE` répondent **204 sans corps** et sont asynchrones : un code créé est visible après ≈ 16,5 s
  (observé 11,4 s : absent ; 16,5 s : présent) ; après `DELETE`, il a disparu dès ≈ 2 s. L'intégration attend avec
  `async_wait_for_auth` et suit les créations en attente pour ne jamais créer de doublon.
- Identifiant d'autorisation à utiliser : le champ chaîne `id` (24 hex), pas l'entier `authId`.
- Codes : 6 chiffres 1–9, ne commencent pas par `12`. Limite par appareil d'après le champ `type` de `GET /smartlock` : **200** sur Smart Lock 3.0 / 4e / 5e génération (`type` 3, 4 et 5, seuil logiciel 190, alerte 180), **100** sur Smart Lock 1.0 / 2.0 (`type` 0) et Opener (`type` 2) (seuil 95, alerte 90) ; type inconnu → 200. Source : [aide Nuki, « Add & manage Keypad entry codes & fingerprints », tableau « Maximum number of users »](https://help.nuki.io/hc/en-001/articles/5543038254353).
- `allowedWeekDays` : masque (lundi 64 … dimanche 1) ; `allowedFromTime` / `allowedUntilTime` en minutes depuis minuit.


### Détecteur de porte

L'API Nuki Web n'a **pas de ressource « door sensor »**. Le Swagger expose `Smartlock.State.doorState` (0 indisponible / non
appairé, 1 désactivé, 2 fermée, 3 ouverte, 4 inconnu, 5 calibrage, 16 non calibré, 240 retiré) et
`doorsensorBatteryCritical`. Observé le 06/12/2026 en lecture seule sur une vraie serrure : `doorState` = 2 (fermée,
détecteur **présent et appairé**), `doorsensorBatteryCritical` = faux. Dans 500 entrées de journal : ouvertures, fermetures
et alertes « porte restée ouverte » (`action` 208, `ajarTimeout` lu dans le journal). L'API ne permet pas de distinguer un
détecteur accessoire d'un détecteur intégré (Smart Lock Pro 5).

Réglages : `autoLock` / `autoLockTimeout` se lisent et s'écrivent via `set_lock_config` (liste blanche déjà en place).
Il n'existe **pas** dans l'API Web, pour cette serrure, de champ `doorSensorEnabled`, de sensibilité, de délai
« porte restée ouverte » à écrire, ni de suppression de sonnette (le champ `doorbellSuppression` est réservé à l'Opener).
L'intégration n'ajoute donc aucune écriture de configuration hors des services gardés existants.

### Télécommande (Fob, type 2)

Une télécommande est une autorisation de type 2 (`enabled`, `name`, `lastActiveDate`, `lockCount`, `remoteAllowed`,
planning éventuel). L'API **n'expose pas la batterie** du Fob. **L'appairage se fait sur la serrure** (application Nuki),
pas par l'API. `config.fobPaired` et `fobAction1/2/3` (0 aucun, 1 déverrouiller, 2 verrouiller, 3 lock'n'go, 4 intelligent)
sont lisibles ; les actions du Fob se règlent via `set_lock_config`. Observé en lecture seule : `fobPaired` vrai, une
télécommande, actions 4/1/2. Dans 500 entrées de journal, aucun `authId` de Fob : le journal porte souvent `trigger` 2
(*button*) **sans** nom ni autorisation, ce qui ne permet pas de distinguer le bouton du corps de serrure et la
télécommande. L'intégration détecte donc un usage principalement par l'avancement de `lastActiveDate` (et `lockCount`)
entre deux cycles, et n'attribue `actor_type=fob` au journal que lorsque `authId` correspond à un type 2. Un appui
`trigger` 2 sans autorisation est classé `button`. La liaison d'une télécommande à un profil (famille, etc.) est
**locale** (`link_fob`), jamais envoyée à Nuki.

### Profils importés (autorisations existantes)

`GET /smartlock/{id}/auth` suffit : chaque autorisation non préfixée `NA-` (code Keypad type 13 avec son dictionnaire
`fingerprints`, compte de l'appli type 0, Fob type 2, badge NFC type 5) est présentée comme un profil « importé »
(lecture seule). Le dernier usage vient de `lastActiveDate` et des lignes de `GET /smartlock/{id}/log` portant un `authId`.
L'**adoption** (type de profil, personne HA) est locale (`adopt_authorization`) : aucune écriture Nuki, et la rotation
(`PUT`/`DELETE /smartlock/{id}/auth`) ne cible que les noms `NA-…` hors autorisations adoptées.

### Nuki Opener (type 2) et autres appareils

`GET /smartlock` renvoie tous les appareils du compte : 0 Smart Lock 1/2, 1 Box, 2 Opener, 3 Smart Door, 4 Smart Lock 3/4,
5 Smart Lock 5 / Pro. Pour un Opener, l'intégration lit `state.state` (0 non appris, 1 en ligne, 3 Ring to Open actif,
5 ouvert, 7 ouverture, 253 démarrage), `state.mode` (3 = mode continu), `state.ringToOpenEnd`, et ignore la batterie
(alimentation par l'interphone). Actions (`POST /smartlock/{id}/action`) : 1 activer Ring to Open, 2 le désactiver,
3 ouvrir (gâche électrique), 6/7 mode continu activé/désactivé. Dans le journal, `deviceType` 2 change le sens des actions
(1/2/3 = RTO activé, désactivé, ouverture) et l'action 224 = **sonnerie** ; `openerLog` donne `flagDoorbellSuppression`,
`activeRto`, `activeCm` et la `source` (0 sonnette, 1 programmation, 2 appli, 3 bouton, 4 Fob, 5 Bridge, 6 Keypad).
Les codes Keypad (type 13) d'un Keypad appairé à l'Opener passent par les mêmes appels `…/auth`. Vérifié en lecture seule le
06/12/2026 : le compte de test ne contient **aucun Opener** (un seul appareil, de type 5) — le support Opener est donc
vérifié contre des données simulées.

## Journal — `smartlock.log`

| Opération | Statut | Où |
|---|---|---|
| `GET /smartlock/{id}/log` | ✅ | activité, arrivée réelle, passages des profils, **refus Keypad** (`state` 224/225/226), **porte** (actions 240 ouverte, 241 fermée, 208 restée ouverte, 209 incohérence), **sonnerie Opener** (action 224 avec `deviceType` 2) ; `get_activity_log` (pagination par `id`, 50 entrées par page) |
| `GET /smartlock/log` (toutes serrures) | ⛔ | une lecture par serrure suffit |

## Compte, notifications, intégrations

| Opération | Statut | Où |
|---|---|---|
| `GET /account` | ✅ | capteur « Compte » |
| `GET/PUT/POST/DELETE /notification…` (webhooks) | 🔧 | méthodes `async_get_notifications`, `async_create_webhook`, `async_delete_notification` ; non utilisées (les webhooks exigent une URL publique) |
| `GET/PUT/DELETE /api/decentralWebhook…` | ✅ (option) | temps réel : `async_get_decentral_webhooks`, `async_create_decentral_webhook`, `async_delete_decentral_webhook` ; **exige le scope OAuth `webhook.decentral` (Nuki Advanced API)** — un jeton d'API simple reçoit 401 (vérifié en lecture seule le 06/12/2026), l'intégration reste alors en sondage |
| `/api/key…` | ⛔ | gestion des clés d'API avancées |
| `GET /account/user` | ✅ | lecture seule des utilisateurs du compte (nom local, e-mail masqué, accès liés), 1 appel/h, onglet *Autorisations* |
| `PUT /account/user`, `GET/POST/DELETE /account/user/{id}` | ⛔ | création / modification / suppression d'utilisateurs : risque élevé |
| `/account/*` (OTP, e-mail, mot de passe, sous-comptes) | ⛔ | gestion de compte : hors périmètre, risque élevé |
| `/address/*` (adresses, unités, réservations, jetons) | ⛔ | produit Nuki Hospitality, non concerné |
| `/opener/*`, `/service/*`, `/company` | ⛔ | catalogues et services tiers |

## Débit et erreurs
Limites indiquées par Nuki : ≈ 4 requêtes/s, 100/min, 1000/h. L'intégration espace les écritures de 0,5 s, applique un
backoff exponentiel (plafond 30 min) sur HTTP 429 et respecte `Retry-After`. 401 → reauth ; 403 → portée manquante ;
426 → compte Nuki Web à mettre à niveau ; 423 → autorisation verrouillée par une opération en cours. Les erreurs sont traduites ; le corps des réponses,
le jeton et les codes ne sont jamais journalisés.

## Webhooks décentralisés — détail

Sources : spécification OpenAPI (`/api/decentralWebhook`, sécurité `oauth2: [webhook.decentral]`) et guide Nuki
« Web API Webhooks ». Le scope `webhook.decentral` n'apparaît pas dans la liste des scopes des jetons d'API
(`account`, `notification`, `smartlock`, `smartlock.readOnly`, `smartlock.action`, `smartlock.auth`, `smartlock.config`,
`smartlock.log`, `smartlock.create`) : il est accordé aux intégrations **Nuki Advanced API** via OAuth2 (flux *code*).

- Enregistrement : `PUT /api/decentralWebhook` `{webhookUrl (https), webhookFeatures[]}` → `{id, secret, …}`.
- Fonctions : `DEVICE_STATUS`, `DEVICE_MASTERDATA`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`, `ACCOUNT_USER`.
- Signature : en-tête `X-Nuki-Signature-SHA256` = HMAC-SHA256 (hex) du corps JSON brut avec `secret`.
- Les changements d'autorisations faits dans l'appli n'arrivent qu'après la synchronisation quotidienne : le sondage reste.

Côté intégration : `webhook.py` (pur, testé avec des messages signés simulés) et `realtime.py` (récepteur Home Assistant,
cloudhook Nabu Casa ou URL externe, réparation « non autorisé », retrait à la désactivation / suppression).
