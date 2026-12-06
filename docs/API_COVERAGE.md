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
| `POST /smartlock/{id}/action` | ✅ | service `lock_action`, entité `lock` optionnelle, cartes (portée `smartlock.action`) |
| `POST /smartlock/{id}/action/{lock,unlock}` et variantes `advanced` | ⛔ | `/action` couvre ces cas avec options (`full_lock`, `force`) |
| `POST /smartlock/{id}/sync` | ✅ | service `sync_lock` |
| `POST /smartlock/{id}/config` | ✅ | service `set_lock_config` (champs validés, liste blanche) |
| `POST /smartlock/{id}/advanced/config` | ✅ | service `set_lock_config` (`advanced_config`) |
| `POST /smartlock/{id}/advanced/openerconfig`, `…/smartdoorconfig` | ⛔ | Opener et Smart Door non pris en charge |
| `POST /smartlock/{id}/web/config`, `POST /bulk-web-config` | ⛔ | configuration Nuki Web, hors périmètre |
| `POST /smartlock/{id}/admin/pin` | ⛔ | donnée sensible, jamais manipulée |
| `POST /smartlock/{id}` , `DELETE /smartlock/{id}` | ⛔ | renommer / supprimer une serrure : hors périmètre |

## Autorisations — `smartlock.auth`

| Opération | Statut | Où |
|---|---|---|
| `GET /smartlock/{id}/auth` | ✅ | cycle de synchro (codes voyageurs et profils), `list_authorizations`, onglet *Autorisations*, capteurs par catégorie, détection d'une **nouvelle autorisation hors intégration** (`nuki_accesxa_unmanaged_auth_created`, identifiants mémorisés, pas d'alerte au premier cycle). Champs lus : `id`, `type`, `name`, `enabled`, `remoteAllowed`, `lockCount`, `lastActiveDate`, `creationDate`, `allowedFromDate`, `allowedUntilDate`, `allowedWeekDays`, `allowedFromTime`, `allowedUntilTime`, `accountUserId`, `fingerprints` (le `code` n'est jamais exposé) |
| `GET /smartlock/{id}/auth/{id}` | ⛔ | la liste suffit |
| `PUT /smartlock/{id}/auth` | ✅ | création des codes Keypad (type 13) : voyageurs, profils, `create_keypad_code` |
| `POST /smartlock/{id}/auth/{id}` | ✅ | mise à jour : dates, horaires, jours, `enabled` (suspension), `update_authorization` |
| `DELETE /smartlock/{id}/auth/{id}` | ✅ | suppression (départ, expiration, orphelins), `delete_authorization` |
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
- Codes : 6 chiffres 1–9, ne commencent pas par `12`, ≤ 200 par serrure (seuil logiciel 190).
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

## Journal — `smartlock.log`

| Opération | Statut | Où |
|---|---|---|
| `GET /smartlock/{id}/log` | ✅ | activité, arrivée réelle, passages des profils, **refus Keypad** (`state` 224/225/226), **porte** (actions 240 ouverte, 241 fermée, 208 restée ouverte, 209 incohérence) ; `get_activity_log` (pagination par `id`, 50 entrées par page) |
| `GET /smartlock/log` (toutes serrures) | ⛔ | une lecture par serrure suffit |

## Compte, notifications, intégrations

| Opération | Statut | Où |
|---|---|---|
| `GET /account` | ✅ | capteur « Compte » |
| `GET/PUT/POST/DELETE /notification…` (webhooks) | 🔧 | méthodes `async_get_notifications`, `async_create_webhook`, `async_delete_notification` ; non utilisées (les webhooks exigent une URL publique) |
| `GET/PUT/DELETE /api/decentralWebhook…`, `/api/key…` | ⛔ | gestion des clés et webhooks avancés |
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
