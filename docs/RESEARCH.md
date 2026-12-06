# Étude de l'existant (3 dépôts + API Nuki Web)

*Étude préalable en français. Prior research notes, in French.*

Dépôts clonés (`--depth 1`, le 03/12/2026) dans `/workspace/research/` : `homeassistant-rental-control`, `nuki_pro`, `hass_nuki_ng`. Swagger officiel téléchargé : `/workspace/research/nuki_swagger.json` (Nuki API **v4.27.1**, source : `https://api.nuki.io/static/swagger/swagger.json` ; `https://api.nuki.io/` n'est qu'une UI JavaScript).

## 1. tykeal/homeassistant-rental-control (Apache-2.0, REUSE)
- **Rôle** : calendrier iCal → créneaux de codes dans **Keymaster** (pas d'API serrure directe).
- **iCal** : lib `icalendar` + `x-wr-timezone` (`coordinator_helpers/calendar_parsing.py`) ; nom du voyageur extrait du SUMMARY/DESCRIPTION par regex (`helpers.get_slot_name` : « Reserved », « Reservation … », « Not available|Blocked » ignorés, code Airbnb `[A-Z][A-Z0-9]{9}`).
- **Codes** (`codegen.py`) : générateurs « 4 derniers chiffres du téléphone », date, UID aléatoire. Piège documenté dans le code : **Booking.com a cessé de publier le téléphone fin sept. 2026** → retomber sur un code non dérivé du téléphone.
- **Architecture** : très mûre (allocator, registry, réconciliation sans état, protected store, check-in tracking, repairs, diagnostics) ≈ 50 k lignes : trop lourde à copier, mais bonne source d'idées (code stocké en Store avant l'appel, protection du séjour en cours, repairs).
- **Réutilisable** : *idées* et regex de nommage ; code possible sous Apache-2.0 (conserver l'en-tête SPDX/copyright Andrew Grimberg, mention des modifications, fichier NOTICE si besoin). Aucun code copié dans Nuki Accès XA : implémentation propre.
- **Manques pour nous** (au 3 décembre 2026, date du clonage) : le projet était surtout pensé avec Keymaster (qui ne gère pas Nuki) ; aucune notion de limite de 200 codes ; pas d'API Nuki.
- **Mise à jour (6 décembre 2026)** : le README actuel documente aussi un mode **sans Keymaster** (« Using Door Codes Without Keymaster »). Toujours pas d'API Nuki ni de plafond de 200 codes.

## 2. msdevio/nuki_pro (MIT, © 2026 msdevio)
- Intégration `cloud_polling` pour Smart Lock 5 : API Nuki Web (jeton Bearer) + MQTT local optionnel. Dans le store HACS par défaut.
- `api.py` : client aiohttp propre (timeout, mapping 401/403/429, **ne jamais `repr()` l'erreur aiohttp car elle peut contenir le jeton**, 204 → `None`). Endpoints utilisés : `GET /smartlock`, `GET|PUT /smartlock/{id}/auth`, `POST|DELETE …/auth/{authId}`, `GET …/log?limit≤50`.
- Entités : un *switch* « Access <nom> » par autorisation (y compris codes Keypad, **code jamais exposé**), événement « Activity » depuis le log (nom, déclencheur, source code/empreinte, codes refusés).
- **Réutilisable (MIT)** : structure du client et du mapping d'erreurs (réécrit ici), tables de correspondance log (action/trigger/state), idée de ne pas exposer les codes. Conserver l'avis de copyright MIT si du code est repris textuellement.
- **Chevauchement** : fait déjà serrure + accessoires ; Nuki Accès XA ne doit **pas** recréer les entités serrure (cohabitation : l'utilisateur garde nuki_pro/Matter pour lock/unlock).
- **Manques** (au 3 décembre 2026, date du clonage) : aucune logique de réservation ni de cycle de vie de codes ; la documentation alors lue décrivait une création de codes à la main.
- **Mise à jour (6 décembre 2026)** : le README actuel documente un service `nuki_pro.create_keypad_code` (création d'un code Keypad avec jours et horaires). Ce n'est donc plus seulement une création « à la main » dans l'interface ; il n'y a toujours pas de cycle de vie lié à un calendrier de réservations.

## 3. kvj/hass_nuki_ng (MIT, © 2021 Konstantin)
- Bridge local (HTTP + webhook HA pour callbacks) + Web API facultative (`web_url = https://api.nuki.io…`). Bridge **non compatible 5ᵉ génération** → inutilisable pour une Pro 5.
- Web : `GET /smartlock`, `GET …/auth`, `GET …/log`, `POST …/auth/{id}` (activer/désactiver), config. Pas de création/suppression de codes.
- Utilise `requests`/exécuteur, pas de client async moderne ; polling simple.
- **Réutilisable (MIT)** : tables d'états (lock/door/opener) et mapping du log ; idée du *webhook HA* pour callbacks (cf. §Écarts). **Manques** : nombreux (pas de Keypad code, projet vieillissant, 0.5.5).

## 4. Synthèse licences
| Source | Licence | Reprise de code | Obligation |
|---|---|---|---|
| rental-control | Apache-2.0 | possible | en-tête SPDX, notice des modifs |
| nuki_pro | MIT | possible | copyright + texte MIT |
| hass_nuki_ng | MIT | possible | copyright + texte MIT |

Choix proposé pour Nuki Accès XA : **MIT** (compatible avec les trois), code écrit from scratch ; ce document sert de traçabilité.

## 5. Vérification de l'API Nuki Web (swagger 4.27.1 + doc PDF « Nuki Web API Documentation » + forum développeurs)
| Point de la consigne | Résultat |
|---|---|
| Base `https://api.nuki.io`, `Authorization: Bearer` | ✅ (swagger : OAuth2 implicite ; jeton API personnel accepté en Bearer) |
| `PUT /smartlock/auth`, `type: 13`, `code`, `smartlockIds`, `allowedFromDate/UntilDate` | ✅ champs présents dans `SmartlockAuthCreate`. `type` : 0 app, 2 fob, **13 keypad**. `accountUserId` non requis pour 13. `name` **32 caractères max**. Dates en UTC ISO 8601. |
| Réponse | ⚠️ **204 + application asynchrone** (pas de corps, pas d'`id` renvoyé) : il faut relire `GET /smartlock/{id}/auth` pour confirmer. Erreurs possibles : 400, **402 (compte non payé), 426 (mise à niveau requise)**, 409. |
| Règles du code (6 chiffres, sans `0`, ne commence pas par `12`) | ✅ dans la doc PDF (« Create a keypad code »), **absentes du swagger** ; code unique par appareil. |
| `GET/DELETE /smartlock/{id}/auth[/{authId}]` | ✅ ; DELETE → 204 asynchrone, **423 Locked** si une opération est en cours sur l'autorisation. Type d'une autorisation lue : `13 = keypad code` (le `3` désigne le Keypad lui-même). |
| `allowedUntilDate` | ⚠️ ne **supprime pas** le code, il le désactive à l'échéance → suppression explicite indispensable (rotation). Au moins `allowedFromDate` requis pour restreindre dans le temps. |
| Limite 200 codes | ✅ aide Nuki : **200 codes Keypad** (Smart Lock 3/4/5, Pro, Ultra, Go), 100 sur Smart Lock 2.0 / Opener ; 20 empreintes ; non publiée dans le swagger. |
| Rate limits | ⚠️ **non publiés officiellement**. Un employé Nuki (forum, 09/2025) cite **4 req/s, 100/min, 1000/h**. 429 possible aussi sans dépasser ces seuils ; ignorer les 429 allonge le blocage. Erreurs 5xx fréquentes → retry. |
| `GET /smartlock/{id}/log` | ✅ 50 entrées max par appel, filtres `authId`, `fromDate`, `toDate`, `action`, `id` (pagination), `limit`. Le log porte `authId`, `name` (nom du code), `trigger` (255 = keypad), `state` (224 code invalide, 225 empreinte, 226 NFC invalide). **→ permet de savoir quel code a ouvert** (donc de détecter l'arrivée réelle). Nuki Web conserve 3 mois. |
| Webhooks/callbacks | ⚠️ Via `PUT /notification` (`os: 2` = webhook, `pushId` = URL, `secret` 40 octets pour signer la charge) ; features `DEVICE_LOGS`, `DEVICE_AUTHS`, `DEVICE_STATUS`. Nécessite l'**« Advanced API Integration »** de Nuki Web (jeton OAuth/Advanced, URL **HTTPS publique** joignable, taux d'erreur webhook > 5 %/24 h → avertissement, suspension possible). Pas adapté à v0.1 → polling du log. |
| Sync Nuki Web | ⚠️ Forum : les autorisations sont stockées dans la serrure ; la synchro vers Nuki Web est asynchrone (jusqu'à plusieurs minutes, « une fois par jour » pour certaines données utilisateur) → toujours prévoir le délai création→visible ; créer à J-2 et non au dernier moment. |
| Matter | ✅ non retenu : aucun contrôle des codes Nuki via Matter. |
