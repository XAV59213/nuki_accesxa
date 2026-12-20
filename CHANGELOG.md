# Changelog

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Les notes sont rédigées en français ; chaque version porte un **résumé en anglais** (`> 🇬🇧`).
*Notes are written in French; every version carries an English summary (`> 🇬🇧`).*

## [0.16.4] — 2026-12-20

> 🇬🇧 **Released 2026-12-20.** The Lovelace cards still reported version 0.16.2 in 0.16.3: every card version constant (`NAC_VERSION`, `NOC_VERSION`, `NAH_VERSION`, `NAM_VERSION`, `NCC_VERSION`, map library) is now aligned with the integration version, and the cards' cache-busting URL (`?v=0.16.4`) forces browsers to load the new files. Also includes the 0.16.3 fix for the reauthentication loop without the `account` scope (#5, #6).

### Corrigé

- **Version des cartes Lovelace alignée** : dans la 0.16.3, les cartes (et la bibliothèque carte) affichaient encore 0.16.2. Toutes les constantes de version des cartes reprennent maintenant celle de l'intégration, et l'URL de chargement des cartes (`?v=0.16.4`) change, ce qui rafraîchit le cache du navigateur.

## [0.16.3] — 2026-12-20

> 🇬🇧 **Released 2026-12-20.** Fixes a reauthentication loop when the Nuki API token does not carry the `account` scope (#5): `GET /account` is now optional, a 401/403 on it is ignored and the result is cached for 24 h. Genuinely invalid tokens are still detected by the `/smartlock` calls. Thanks to @chenxiaokeng666-prog (#6).

### Corrigé

- **Boucle de réauthentification sans le droit `account`** (#5) : avec un jeton Nuki limité aux droits documentés, `GET /account` répondait 401 et Home Assistant redemandait sans cesse de se reconnecter. `_maybe_account` traite désormais les erreurs 401/403 de ce point d'accès comme facultatives et garde le résultat 24 h ; un jeton vraiment invalide reste détecté par les appels `/smartlock`. Nouveaux tests dans `tests/test_lock_account.py`. Merci à @chenxiaokeng666-prog (#6).

## [0.16.2] — 2026-12-14

> 🇬🇧 **Released 2026-12-14.** Two fixes requested by the HACS default-repository review (hacs/default#15785). The map no longer loads Leaflet from a public CDN: Leaflet 1.9.4 (BSD 2-Clause) is now bundled in `frontend/leaflet/` and served from the integration's own static path (only the OpenStreetMap tiles still come from the Internet, so the map's JavaScript no longer depends on any CDN). iCal feeds are now parsed in the executor instead of the event loop, so reading named time zones (`TZID`) from disk and parsing large calendars no longer block Home Assistant; UTC instants no longer use `ZoneInfo` at all. No change in behaviour otherwise.

### Corrigé

- **Leaflet embarqué, plus de CDN** (revue HACS) : la bibliothèque carte (`nuki-accesxa-map-lib.js`) téléchargeait `leaflet.js` et `leaflet.css` depuis `unpkg.com` à chaque affichage d'une carte, ce qui exécutait du code tiers dans l'interface de Home Assistant et empêchait la carte de fonctionner sans accès à ce service. Leaflet **1.9.4** (dossier `custom_components/nuki_accesxa/frontend/leaflet/` : `leaflet.js`, `leaflet.css`, `images/`, `LICENSE`, fichiers identiques à l'archive npm officielle) est maintenant livré avec l'intégration et chargé, à la demande, depuis le chemin statique déjà servi pour les cartes (`/nuki_accesxa_static/leaflet/…`, URL calculée à partir de celle du script, aucun hôte en dur). Seules les tuiles OpenStreetMap viennent encore d'Internet ; sans elles, la liste des coordonnées et les liens restent affichés. Les mentions d'unpkg sont retirées des cinq README, de `SECURITY.md` et de `docs/ARCHITECTURE.md`.
- **Fuseaux horaires hors de la boucle d'événements** (revue HACS) : l'analyse d'un flux iCal (`parse_ics`) lisait la base de fuseaux (`ZoneInfo`, accès disque) directement dans la boucle d'événements de Home Assistant. Elle s'exécute désormais dans l'exécuteur (`hass.async_add_executor_job`), ce qui sort aussi du fil principal l'analyse des gros calendriers. Les horaires en UTC (« Z ») utilisent maintenant `datetime.UTC` et ne lisent plus aucun fichier de fuseau. Aucun autre appel à `parse_ics` ni à `ZoneInfo` dans l'intégration (les autres modules emploient `dt_util.get_default_time_zone()`, mis en cache par Home Assistant).

### Modifié

- **Licence tierce** : Leaflet est distribué sous licence BSD 2-Clause (© Volodymyr Agafonkin) ; le texte est dans `frontend/leaflet/LICENSE` et chaque README le signale dans sa section Licence.
- **Tests** : nouveaux tests sur l'absence de CDN dans la bibliothèque carte, l'intégrité des fichiers Leaflet embarqués (sommes SHA-256, licence, images référencées par la feuille de style), la résolution des URL relativement au script, l'UTC sans `ZoneInfo`, le fuseau nommé d'un flux et l'exécution de l'analyse iCal dans l'exécuteur (test Home Assistant).
- Merci à l'équipe de relecture de la liste par défaut de HACS pour ces deux remarques.

## [0.16.1] — 2026-12-13

> 🇬🇧 **Released 2026-12-13.** Dutch translation corrections proposed by Slimme-woning.nl (Sjoerd Brenninkmeijer), applied to the Dutch README, the Dutch interface translations, the Dutch blueprints and the Dutch texts of the Lovelace cards. Displayed text only: no key, entity ID, action name or state value changed.

### Modifié

- **Néerlandais relu par Slimme-woning.nl (Sjoerd Brenninkmeijer)** : toutes les corrections proposées sont appliquées dans `README.nl.md`, `translations/nl.json`, les 15 blueprints `blueprints/automation/nuki_accesxa/nl/` et, avec les mêmes règles, dans les textes néerlandais des cartes Lovelace (non relus par Sjoerd). Merci à lui pour cette relecture attentive.
  - Vocabulaire : *familie* → *gezin* (profil **Gezin**), *doorgang* → *binnenkomst*, *dienst* → *actie* pour les actions Home Assistant (sauf « Apparaten en diensten » et le groupe de profils **Diensten**), un seul nom **Huisoppas** pour le profil gardien, *Identificatie* → *ID*, *verschuiving* → *vertraging*, *accommodatie* → *woning* et *verhuur* → *verhuurwoning* quand il désigne le logement, *afstandsbediening* → *Fob*, *NFC-badge* → *NFC-tag*, *kaart* → *landkaart* pour la carte géographique, article unique « het Keypad », guillemets droits '…' au lieu de «…».
  - Verbes séparables écrits en un mot (*openstaat*, *aanstaat*, *opengelaten*) et une vingtaine de formulations corrigées dans l'interface, les blueprints et le manuel (par exemple « Uit te voeren acties », « Autorisaties opvragen », « vervroegd vertrek », « Verscherpte melding »).
  - Seul le texte affiché change : clés JSON, identifiants d'entités, noms d'actions et valeurs d'états inchangés.
  - Même alignement dans les textes néerlandais du code Python : notifications et messages (`messages_extra.py`), résumé Assist (`summary.py` : « Woning bezet / vrij ») et modèle de message d'accueil (`welcome_texts.py` : « Uw deurcode » au lieu de « toetsenbord van de deur », comme dans le blueprint). La raison « lege accommodatie » devient « geen gasten », comme dans le blueprint, et l'option citée dans le message de vacances reprend son vrai libellé.

## [0.16.0] — 2026-12-13

> 🇬🇧 **Released 2026-12-13.** Margins between two consecutive stays are now bounded so the outgoing and incoming guest codes are never valid at the same time (the gap is split in the middle; with no gap or overlapping source stays, margins are dropped but booked hours are never shortened). Keypad code creation (`PUT /smartlock/auth`) is never retried blindly: after a timeout, network error or 5xx the authorization list is re-read and the code is looked up by its `NA-…` name; if it is not there yet it is marked pending and checked at the next sync, so no duplicate code is created. New `early_checkout` action (and card button) ends the current guest's code now, marks the stay as checked out, fires the departure event once and is remembered across restarts so the next calendar sync never recreates the code; new per-rental **Stay state** sensor (`no_reservation`, `awaiting_checkin`, `checked_in`, `checked_out`) with a `source` attribute (`automatic`, `door_code`, `early_checkout`) and no guest name or email.

### Ajouté

- **Départ anticipé** : nouvelle action `nuki_accesxa.early_checkout` (administrateur ; `property_id`, `reservation_key` facultatif = séjour en cours) et bouton **« Départ anticipé »** avec confirmation sur la carte (séjour en cours). Le code du voyageur s'arrête **maintenant** (suppression vérifiée de la 0.15.0 : backoff et réparation si Nuki n'applique pas), le séjour est marqué **parti**, l'événement `nuki_accesxa_departure` part **une seule fois** (avec `early_checkout: true` et `checked_out`), l'occupation passe à libre. Le départ est **mémorisé** (`.storage`) avant tout appel à Nuki : après un redémarrage ou une nouvelle lecture du calendrier, le code n'est **jamais recréé** et un code encore présent est supprimé à la synchronisation suivante. Réponse : clé du séjour, heure, codes supprimés / en attente ; un second appel ne fait rien. Erreurs traduites : logement inconnu, résidence principale, aucun séjour en cours. Le souvenir du départ est oublié deux jours après la fin prévue, une fois le séjour sorti du calendrier.
- **Capteur « État du séjour »** (par location, énumération) : `no_reservation` (aucune réservation), `awaiting_checkin` (le code du prochain séjour est valable, personne n'est arrivé), `checked_in` (séjour en cours, ou voyageur déjà entré avec son code pendant la marge), `checked_out` (pendant 24 h après un départ, sauf si le code suivant est déjà valable). Attribut `source` : `automatic` (heure atteinte), `door_code` (ouverture par le code du séjour vue dans le journal Nuki), `early_checkout` ; autres attributs : clé du séjour, arrivée, départ, arrivée réelle, départ effectif. **Aucun nom, e-mail ni code.** États, attributs, icônes et action traduits dans les cinq langues. Calcul pur dans `stay_state.py`, à partir des données mémorisées : même état après un redémarrage. Tests : `tests/test_stay_state.py`, `tests_ha/test_ha_m6.py`.

### Modifié

- **Aucun doublon de code après une erreur ambiguë** (`api.py`, `coordinator.py`) : la création d'un code (`PUT /smartlock/auth`) n'est **plus jamais rejouée automatiquement**. Après un délai dépassé, une erreur réseau ou un 5xx, l'intégration **relit la liste** des autorisations et cherche le nom `NA-…` attendu : s'il y est, la création est considérée faite ; sinon le code est marqué **« en attente »** (10 min) et n'est pas renvoyé, car Nuki applique les créations en asynchrone et peut encore l'ajouter. Il est retrouvé par son nom au cycle suivant, ou recréé une seule fois après le délai (même code). Vaut pour les codes voyageurs, les profils et le code ménage ; un code temporaire en échec est annulé comme avant. Les autres `PUT` (webhooks) ne sont plus rejoués non plus ; `GET`, `POST` et `DELETE` gardent leurs deux nouvelles tentatives sur 5xx. Une création en attente qui apparaît chez Nuki sort aussitôt de l'attente. Tests : `tests/test_cov_pure.py`, `tests_ha/test_ha_m1.py`.
- **Marges bornées entre deux séjours consécutifs** (rotation le même jour, `rotation.code_windows`) : si la marge après le séjour A et la marge avant le séjour B se chevauchent, l'intervalle entre le départ de A et l'arrivée de B est **partagé en son milieu** ; le code de A expire au plus tard au milieu, celui de B commence au plus tôt au milieu. Départ et arrivée à la même heure : A s'arrête et B commence à cette heure. Séjours qui se chevauchent dans la source : plus de marge entre les deux, mais les heures réservées ne sont jamais raccourcies. Un code existant créé avec les anciennes marges est **raccourci par une mise à jour** au cycle suivant (pas de recréation). L'état des codes et la détection d'arrivée réelle utilisent la même fenêtre. Tests : `tests/test_turnover.py`.

## [0.15.0] — 2026-12-13

> 🇬🇧 **Released 2026-12-13.** Reliability fixes from the 13 December 2026 audit. An empty or truncated iCal feed no longer deletes guest codes: a code goes only after its reservation has been missing for N successful syncs in a row (new option, default 3, 1–10), and never during a stay in progress or starting within 24 h (a repair is raised instead). Authorization updates always send the five `allowed*` fields plus name / enabled / remoteAllowed, as Nuki recommends. The Keypad code limit now depends on the device: 200 on Smart Lock 3.0 / 4th / 5th gen, 100 on Smart Lock 1.0 / 2.0 and Opener. Deletions Nuki accepts but does not apply are verified, retried with exponential backoff and reported as a repair after 3 failures. CI gains a Home Assistant 2026.8 job (minimum version), ruff and a coverage report. Quality scale work: strict mypy now reports 0 errors and the CI mypy job is blocking; the config flow is fully covered by tests (100 %) and overall line coverage reaches 95 %; the account-users "missing scope" status is no longer cleared right after being set; lock sensors, the lock entity and Opener entities are added as soon as Nuki returns the lock; a calendar event with an unreadable date is skipped instead of interrupting the whole calendar.

### Ajouté

- **Appareils dynamiques** : toute serrure ou tout Opener du compte Nuki est créé **automatiquement** (appareil, capteurs d'état, batterie, firmware, capteurs binaires, entité serrure et entités Opener selon vos options) au prochain rafraîchissement, **sans rattachement à un logement** ; on peut rattacher ensuite dans les options sans doublon (mêmes identifiants uniques, même appareil). Les entités qui dépendent d'un logement (autorisations, résumé d'assistance, batterie à remplacer, ouverture de la porte, empreintes et codes importés) n'existent que pour une serrure rattachée et sont retirées si on la détache. Une serrure supprimée du compte Nuki voit son appareil retiré ; une liste vide renvoyée par Nuki ne retire jamais rien. Un appel de plus par rafraîchissement (`GET /smartlock`), aucune écriture ni lecture du journal pour une serrure non rattachée. Tests : `tests_ha/test_ha_dynamic.py`.
- **Option « Synchronisations sans la réservation avant suppression du code »** (*Configurer → Réglages*, par défaut **3**, de 1 à 10), traduite dans les cinq langues. Un code voyageur dont la réservation a disparu du calendrier n'est supprimé qu'après ce nombre de **synchronisations réussies consécutives** sans elle ; si elle réapparaît entre-temps, le compteur repart de zéro. Un calendrier en erreur ne compte pas (aucune suppression, comme avant). L'action `cleanup_orphans` ignore ce délai, jamais la protection ci-dessous. Mettre 1 rétablit l'ancien comportement (suppression immédiate).
- **Protection des séjours en cours ou imminents** : un code dont la fenêtre a commencé ou commence dans les **24 h** n'est jamais supprimé parce que la réservation a disparu du flux. La réparation **« Réservation disparue du calendrier pendant un séjour »** liste les codes concernés (noms `NA-VOY-…`, jamais le nom du voyageur ni le code) ; elle se lève d'elle-même quand la réservation revient ou que le code expire à sa date prévue. Le garde-fou anti-suppression massive (`limit_destructive`) reste en place.
- **Vérification des suppressions** : après un `DELETE` (codes voyageurs, profils, ménage, codes temporaires), l'intégration vérifie que l'autorisation a bien disparu. Sinon elle garde un compteur d'échecs mémorisé (`.storage`), réessaie avec un délai exponentiel (**15 min, 30 min, 1 h… au plus 24 h**) et ouvre la réparation **« Suppression de code non appliquée par Nuki »** après **3 échecs** ; la réparation et le compteur disparaissent dès que Nuki a réellement supprimé l'autorisation. Un profil dont l'ancien code n'a pas pu être supprimé n'est pas recréé en double.
- **Limite de codes par appareil** (`keypad_limits.py`) : **200** codes sur Smart Lock 3.0 / 4e / 5e génération (arrêt à 190, alerte à 180, inchangé) ; **100** sur Smart Lock 1.0 / 2.0 et Opener (arrêt à **95**, alerte à **90**). La limite suit le champ `type` renvoyé par Nuki pour chaque serrure (type inconnu : 200). Source : aide Nuki, article « Add & manage Keypad entry codes & fingerprints », tableau « Maximum number of users » (https://help.nuki.io/hc/en-001/articles/5543038254353). Capteur *Codes Keypad* (attribut `limit`), carte (statut par serrure), réparations « limite bientôt atteinte / atteinte » et action `create_keypad_code` utilisent la limite de la serrure.
- Tests : `tests/test_reliability.py` (16 tests purs) et `tests_ha/test_ha_reliability.py` (13 tests Home Assistant, faux serveur Nuki, aucune écriture réelle) : suppression à la 3e synchronisation, remise à zéro, option à 1, séjour en cours et imminent protégés (même avec `cleanup_orphans`), suppression non appliquée avec backoff, réparation et levée, conservation après redémarrage, limites 100 / 200 selon l'appareil, nouvelle option dans le flux.

### Modifié

- **Échelle de qualité : Silver atteint (auto-évaluation)** : couverture de lignes combinée **98 %**, **chaque module au-dessus de 95 %** (nouveaux tests : API Nuki, réglages, activité, autorisations, coordinateurs, codes temporaires, mode vacances, calendriers, batterie, journal des entrées, notifications, WebSocket) ; `test-coverage` et `dynamic-devices` passent à **done** (48 done / 0 todo / 6 exempt).
- **Mises à jour d'autorisation toujours complètes** (recommandation Nuki du 1er juin 2026) : chaque `POST /smartlock/{id}/auth/{id}` envoie `allowedFromDate`, `allowedUntilDate`, `allowedWeekDays`, `allowedFromTime` et `allowedUntilTime`, ainsi que `name`, `enabled` et `remoteAllowed`, repris de l'autorisation actuelle (relue au besoin) — y compris pour suspendre / réactiver un profil ou décaler les dates d'un séjour. Le code PIN n'est jamais renvoyé sauf s'il change ; une autorisation introuvable n'est pas écrite. Évite qu'une mise à jour partielle efface des restrictions de jours ou d'horaires.
- La description de la réparation « limite de codes bientôt atteinte » affiche la limite réelle de la serrure au lieu de 200.
- **CI** : nouveau banc **« HA minimale 2026.8 (Python 3.14) »** (version minimale de `hacs.json`, `pytest-homeassistant-custom-component==0.13.357`, HA 2026.8.3) ; **ruff** (`ruff.toml`, règles modérées) ; **rapport de couverture** (tests purs, et tests purs + banc HA sur la version stable) dans le résumé du run ; job **mypy strict** (bloquant depuis qu'il est à 0 erreur). `mypy.ini` accepte les réexportations implicites de Home Assistant (faux positifs `LockEntityFeature`, `websocket_command`…).
- **Échelle de qualité Home Assistant** : mypy en mode strict passe à **0 erreur** (190 avant ; nouveau module `jsonutil.py` pour lire le JSON Nuki sans `Any` implicite, `probatio` importé seulement pour le typage sur HA 2026.9+, `voluptuous` à l'exécution pour rester compatible HA 2026.8) ; le job CI **mypy devient bloquant**. `quality_scale.yaml` réévalué règle par règle avec les mesures réelles.
- **Tests** : nouveaux tests Home Assistant pour chaque étape et chaque erreur des assistants (configuration, options, réauthentification, reconfiguration : `config_flow.py` couvert à **100 %**), plateformes (serrure, Opener, webhooks), actions, interrupteurs, WebSocket des cartes, journal Nuki (porte, accès existants, télécommande, refus Keypad) et erreurs de cycle ; couverture combinée portée à **95 %** (87 % avant).
- Un événement de calendrier dont la date est illisible est **ignoré** au lieu d'interrompre la lecture de tout le calendrier.
- Les capteurs binaires de serrure, l'entité serrure et les entités Opener sont **ajoutés dès que Nuki renvoie la serrure** (et non plus seulement si elle était connue au démarrage).
- Corrections mineures issues de ruff et mypy (imports `collections.abc`, `TimeoutError`, annotations, doublons dans une liste de mots du message d'accueil) ; `quality_scale.yaml` : en-tête et mesures mis à jour.
- Documentation : FAQ des cinq README (limite selon l'appareil, calendrier vide, suppression non appliquée), tableau des entités, `docs/API_COVERAGE*.md`.

### Corrigé

- **Calendrier Home Assistant : événements sur la journée entière.** Home Assistant renvoie alors une simple date (« 2026-12-16 ») : elle était lue comme minuit **sans fuseau horaire**, sans appliquer les heures d'arrivée et de départ du logement. Elle prend maintenant l'heure d'arrivée (début) ou de départ (fin) du logement, et une heure sans fuseau reçoit celui du logement. Test : `tests_ha/test_ha_cov_d.py`.
- Utilisateurs du compte Nuki Web : quand le jeton n'a pas la portée « compte », l'état **« portée manquante »** (`users_error: forbidden`, affiché par la carte) n'est plus effacé juste après avoir été positionné.

## [0.14.3] — 2026-12-11

> 🇬🇧 **Released 2026-12-11.** The 15 automation blueprints, until now bilingual French / English only, are also available in German, Italian and Dutch, in separate files under `blueprints/automation/nuki_accesxa/de/`, `it/` and `nl/` (same file names, same logic).

### Ajouté

- **Blueprints en allemand, italien et néerlandais** : les blueprints de Home Assistant n'ont pas de mécanisme de traduction, donc chaque blueprint bilingue français / anglais a désormais une version par langue dans un sous-dossier : `blueprints/automation/nuki_accesxa/de/`, `it/` et `nl/` (15 fichiers par langue, 45 fichiers, même nom de fichier que la source). Nom (avec l'étiquette du type de logement traduite), description, noms et descriptions des entrées, libellés des options des sélecteurs, alias des étapes et textes des notifications sont dans la langue du dossier. Déclencheurs, conditions, actions, sélecteurs, valeurs par défaut et `!input` sont identiques à la source ; seul `source_url` pointe vers le fichier traduit.
- Dans ces versions, l'entrée *Langue du message* propose les cinq langues (français, anglais, allemand, italien, néerlandais) et vaut par défaut la langue du dossier ; les textes de notification gardent les versions française et anglaise et ajoutent les trois nouvelles, et le bouton « Créer un code 2 h » de la sonnerie est traduit lui aussi. Les 15 blueprints bilingues d'origine ne changent pas.
- Documentation : les boutons d'import de `README.de.md`, `README.it.md` et `README.nl.md` visent les versions traduites, avec un paragraphe qui l'explique ; `README.md`, `README.en.md` et `info.md` signalent les nouvelles versions.
- Tests : présence des 45 fichiers, logique identique à la source, textes dans la langue du dossier, étiquettes traduites, compilation des gabarits et liens d'import des README par langue.
- **Bouton d'import du blueprint *Code ménage par séjour*** (`cleaner_code`), qui manquait : ajouté juste après *Message d'accueil* dans la section Blueprints de `README.md`, `README.en.md`, `README.de.md`, `README.it.md` et `README.nl.md` (versions traduites pour de/it/nl), avec une description d'une ligne dans chaque langue. `info.md` ne liste pas les boutons. Les tests des liens d'import exigent désormais les 15 blueprints.

## [0.14.2] — 2026-12-11

> 🇬🇧 **Released 2026-12-11.** Full READMEs in German, Italian and Dutch, a language switcher on every README and on `info.md`, and an “In the press” section listing five articles from 9 December 2026. Dutch (Nederlands) joins French, English, German and Italian: setup wizard, options, entities, repairs, actions, Lovelace cards (language selector included), notifications, welcome message and Assist sentences. Blueprints stay bilingual French / English.

### Ajouté

- **Néerlandais** : `translations/nl.json` (966 textes, mêmes clés et mêmes champs `{...}` que l'anglais), dictionnaires des cinq cartes Lovelace (carte principale, calendrier, historique, vue d'ensemble, carte) avec « Nederlands » dans le sélecteur de langue, notifications (`messages_extra.py`), message d'accueil (jours, mois, modèle par défaut au vouvoiement « u »), phrase Assist du résumé de la serrure. La langue suit celle de Home Assistant ; les autres langues retombent toujours sur l'anglais.
- L'action `render_welcome_message` accepte `language: nl`.
- Tests : parité des clés et des champs étendue au néerlandais (traductions, notifications, cartes).
- **README dans chaque langue** : `README.de.md`, `README.it.md` et `README.nl.md`, traductions complètes de `README.md` / `README.en.md` (même structure, mêmes images, badges et liens ; blocs de code inchangés, seuls les commentaires sont traduits).
- Sélecteur de langue en tête de tous les README et de `info.md` (liens absolus GitHub dans `info.md`, affiché par HACS) : 🇫🇷 Français · 🇬🇧 English · 🇩🇪 Deutsch · 🇮🇹 Italiano · 🇳🇱 Nederlands.
- Section **« Ils en parlent »** (In the press / In der Presse / Ne parlano / In de media) dans chaque README, avec un mot de remerciement et les cinq articles du 9 décembre 2026 : SmarthomeAssistent et simon42 (DE), SmartDomotica (IT), Slimme Woning et Tink (NL).
- Tests : sélecteur de langue, structure, images et liens internes vérifiés pour les cinq README.

### Modifié

- Les blueprints restent bilingues français / anglais (non traduits en néerlandais).

## [0.14.1] — 2026-12-11

> 🇬🇧 **Released 2026-12-11.** German (Deutsch) and Italian (Italiano) join French and English: setup wizard, options, entities, repairs, actions, Lovelace cards (language selector included), notifications, welcome message and Assist sentences. Blueprints stay bilingual French / English.

### Ajouté

- **Allemand et italien** : `translations/de.json` et `translations/it.json` (966 textes chacun, mêmes clés et mêmes champs `{...}` que l'anglais), dictionnaires des cinq cartes Lovelace (carte principale, calendrier, historique, vue d'ensemble, carte) avec le sélecteur de langue « Deutsch » / « Italiano », notifications (`messages_extra.py`), message d'accueil (jours, mois, modèle par défaut), phrase Assist du résumé de la serrure. La langue suit celle de Home Assistant ; les autres langues retombent toujours sur l'anglais.
- L'action `render_welcome_message` accepte `language: de` et `language: it`.
- Tests : parité des clés et des champs entre l'anglais, le français, l'allemand et l'italien (traductions, notifications, cartes).

### Modifié

- Les blueprints restent bilingues français / anglais (non traduits en allemand ni en italien).

## [0.14.0] — 2026-12-11

> 🇬🇧 **Released 2026-12-11.** Answers feature request #4 (pet sitter, neighbours with the same code every time, strangers with a new code each time). Calendar-driven access profiles get two options: **Keep the same code between events** (with no event the Keypad code is *disabled* at Nuki, never deleted, and kept in Home Assistant; at the next event it is re-enabled with the same code and that event's dates; an authorization deleted outside the integration is recreated with the same code, or with a new one — logged without the code — if the code is taken or refused; vacation mode never re-enables a kept code outside its events; an unreachable calendar never cuts it) and **Event title filter** (case-insensitive text, so one shared calendar can serve several profiles). New profile statuses *waiting for the next event* / *suspended between events*, translations FR/EN, card, README and FAQ. Fixes a bug found while testing: editing a profile through a service or the card while vacation mode was on wrote the vacation suspension into the stored configuration of every held profile.

### Ajouté

- **Garder le même code entre les événements** (*Options → Ajouter un profil d'accès* / *Modifier / suspendre un profil*, champ `keep_code` des actions `create_profile` / `update_profile`) pour un profil lié à un calendrier. Sans événement, le code est **désactivé chez Nuki, jamais supprimé**, et conservé dans Home Assistant ; à l'événement suivant (dans la fenêtre « créer le code N jours avant ») il est réactivé avec **le même code** et les dates de cet événement, par une seule mise à jour (l'API répond 204 et applique ~16 s plus tard : l'ordre est idempotent, jamais de doublon ni de suppression). Un code gardé compte dans la limite de 200 codes (seuil logiciel 190).
- **Autorisation supprimée hors de l'intégration** (appli Nuki) : recréée avec le **même code** au prochain événement ; si ce code est pris par une autre autorisation ou refusé par Nuki (400 / 409 / 422), un **nouveau code** est généré et un avertissement est journalisé (sans le code). Rien n'est recréé entre deux événements.
- **Filtre sur le titre de l'événement** (`title_filter`) : seuls les événements dont le titre contient ce texte (sans tenir compte de la casse) comptent pour le profil, ce qui permet à **un même calendrier** de servir plusieurs profils (gardien d'animaux, voisins, visiteurs). Le titre reste dans Home Assistant (jamais envoyé à Nuki).
- **Statuts** *En attente du prochain événement* (`waiting`) et *Suspendu entre les événements* (`between`) pour le capteur *Accès …*, la carte principale (puces « Même code entre les événements » et « Titre contient … », prochain événement) et la vue d'ensemble ; attributs `keep_code`, `title_filter` et `next_window` (dates seulement, jamais de code).
- Tests : 12 nouveaux tests purs et 18 tests avec un vrai Home Assistant (cycle complet, 204 asynchrone, filtre de titre, autorisation supprimée dehors, code pris ou refusé, calendrier injoignable, mode vacances, options, services, carte).

### Corrigé

- **Modifier un profil pendant le mode vacances** (action `update_profile` / `set_profile_enabled`, carte) écrivait la suspension des vacances dans la configuration de **tous** les profils suspendus : ils restaient suspendus après la fin des vacances. La configuration est maintenant lue sans la superposition des vacances.
- **Calendrier injoignable** : pour un profil à code fixe, la dernière fenêtre connue est conservée au lieu de supprimer le code (un profil sans code fixe garde son comportement d'avant).

### Modifié

- **Mode vacances** : un profil à code fixe est suspendu comme les autres ; à la fin des vacances, le calendrier décide (jamais de réactivation hors événement).
- Les mises à jour de profils utilisent `profiles_of(effective=False)` ; version portée à 0.14.0 (manifeste, cartes).

## [0.13.1] — 2026-12-06

> 🇬🇧 **Released 2026-12-06.** On a real 0.13.0 install (6 Dec 2026, Europe/Paris), a temporary Keypad code labelled « Livreur » unlocked the door, but no camera snapshot arrived in the notification. Several gaps, confirmed against Home Assistant Production and a read-only Nuki Web log: (1) after a reload, the first log cycle silently recorded events and advanced the cursor, so an entry only a few minutes old (still within the 10-minute photo window) was never photographed, and later polls never saw it again; the poll also only fetched the latest log page; (2) after single use or expiry the local temp-code record was deleted immediately, so a slightly late log could no longer be attributed (« Livreur est entré » was lost); (3) « last opened by » ignored temporary codes; (4) a failed snapshot sent no fallback text; (5) images were only attached if the notify service still started with `mobile_app_` (a renamed companion service got text only; an SMS target such as `notify.papa` cannot carry an image). The first cycle now still processes entries younger than ~10 minutes, every poll walks all log pages since the cursor, a tombstone keeps the temp-code label for 3 hours after purge, « last opened by » includes temp codes, a text notification is sent if the snapshot fails or no camera is set, and the options / status page warn when the photo is on without a camera or when the notify target cannot show an image.

### Corrigé

- **Premier cycle après un (re)démarrage ou un rechargement** : les entrées du journal de moins de ~10 minutes (`PHOTO_MAX_AGE`) ne sont plus assourdies (`silent=True`). Sur l'installation réelle, le journal a été lu la première fois à 18:04 (Europe/Paris) alors que le code « Livreur » avait ouvert à 17:58 ; l'entrée était enregistrée en silence, le curseur avançait, et les cycles suivants ne la revoyaient plus.
- **Pagination du journal** : chaque interrogation part du dernier identifiant / de la dernière date traités et parcourt jusqu'à cinq pages, plus seulement la page la plus récente (ce qui laissait un trou au-delà de 50 événements).
- **Code temporaire échu ou à usage unique** : chez Nuki le code est bien retiré, mais une *pierre tombale* locale (libellé, dates, sans le code) est conservée 3 heures, le temps d'attribuer une entrée tardive du journal et d'envoyer « Livreur est entré ». Le capteur *Codes temporaires* ne les compte plus (il passait à 0 dès la suppression).
- **« Dernière ouverture par »** prenait seulement les profils / accès existants / télécommandes du journal d'activité, et ignorait les codes temporaires (le capteur pouvait rester sur « Nuki Web »).
- **Repli texte** : si la photo est demandée mais que l'instantané échoue, ou qu'aucune caméra n'est configurée, une notification texte est tout de même envoyée (quand les notifications sont activées). Un avertissement est aussi journalisé (sans le code).
- **Image non jointe** si le service de notification ne commençait plus par `mobile_app_` : un service d'appli *renommé* (ex. `notify.iphone_papa`) recevait le texte sans cliché. L'image (lien signé, URL absolue si Home Assistant en a une) est maintenant jointe aux services Companion, y compris après un renommage, et à un groupe qui les contient. Un SMS (ex. `notify.papa` / Free Mobile) ne peut toujours pas transporter d'image : il faut `notify.mobile_app_iphone_papa` (ou l'équivalent Companion).
- **Deux notifications** : le premier usage envoyait « code utilisé » *sans* photo, puis éventuellement une seconde notification avec le cliché. Il n'y en a plus qu'une, avec le cliché lorsque la photo à chaque entrée est activée.
- Si le journal Nuki n'a pas de `name`, le nom de l'autorisation (`NA-TMP-…`) est utilisé pour reconnaître le code.

### Modifié

- Options (*Photo à chaque entrée*, *Cibles des notifications*) et carte d'état : avertissement explicite si la photo est activée sans caméra, s'il n'y a aucune cible, ou si la cible n'est pas une appli mobile (pas d'image possible). Les textes précisent que les codes temporaires sont concernés, et de choisir le service Companion (`notify.mobile_app_…`).

## [0.13.0] — 2026-12-06

> 🇬🇧 **Released 2026-12-06.** Three features. (1) **Door left open** (primary homes and rentals): per-home delay, reminders with
> acknowledge/snooze, a stronger alert when night mode is on, everyone is away, vacation mode is on or a rental is vacant; a binary sensor, a
> last-opening sensor, an event and notifications through the existing targets; the integration never locks the door by itself. (2) **Automatic cleaning
> code** (rentals, opt-in): after each departure a Keypad code named `NA-MSJ-…` is valid from departure (+ offset) to the next arrival (− margin), or
> for a default length, then deleted; 190-code soft limit, 5 Nuki writes per hour, background sync (never blocks startup); skip/regenerate actions;
> shown in the access planning and the overview card. (3) **Ready-made welcome message** (rentals): a per-home template (French default) rendered for a
> stay as a service response and an admin-only persistent notification; the code is included only if an administrator asks for it and is never stored,
> logged or put in an attribute; nothing is ever sent to the guest. **Fix (priority):** a temporary code could show « Active » without ever existing on Nuki Web
> (silent failure when the lock list was empty or the new authorization never appeared). Creation now fails loudly and rolls back, the card cross-checks the real Nuki
> authorizations (« Pending » / « Error: not created on Nuki »), a repair + notification flag ghost codes and a *Retry* action recreates them. Also a future-HA
> readiness audit (manifest `categories`) and a HACS default-repository requirements audit.

### Ajouté

- **Porte restée ouverte** (location **et** maison principale) : délai par maison (Options → *Porte restée ouverte*), capteur binaire
  **Porte restée ouverte**, capteur **Dernière ouverture de la porte**, événement `nuki_accesxa_door_left_open` et notifications via les cibles existantes,
  rappels à intervalle réglable (maximum configurable) avec **Acquitter** / **Reporter** (boutons, action `nuki_accesxa.acknowledge_door_open`,
  boutons de notification). Alerte **renforcée** (délai plus court, notification critique) en mode nuit, quand tout le monde est parti, en mode vacances
  ou pour une location vide. L'intégration **ne verrouille jamais** automatiquement. Section dédiée dans la carte d'ensemble et la carte principale.
- **Code ménage automatique** (location, option par logement : *Code ménage par séjour*) : après chaque départ, code Keypad `NA-MSJ-…` valable du départ
  (+ décalage) à la prochaine arrivée (− marge) ou pendant une durée par défaut sans séjour suivant, puis supprimé. Respecte la limite souple de
  **190 codes**, un plafond de **5 écritures Nuki par heure** et la synchronisation en arrière-plan de la 0.12.1. Capteurs **Code ménage actif** et
  **Prochain ménage**, créneaux dans le *Planning des accès* et la carte d'ensemble, actions `regenerate_cleaner_code` et `skip_cleaner_code`,
  événement `nuki_accesxa_cleaner_code` (sans code), blueprint dédié.
- **Message d'accueil prêt** (location, option : *Message d'accueil*) : modèle par logement (français par défaut ; marqueurs `{prenom}`, `{arrivee_date}`,
  `{arrivee_heure}`, `{depart_date}`, `{depart_heure}`, `{adresse}`, `{instructions}`, `{wifi}`, `{code}`…), bouton **Préparer le message d'accueil** et
  action `nuki_accesxa.render_welcome_message` (réponse de service). Le **code** n'est inclus que si un **administrateur** le demande explicitement ;
  la notification persistante n'en contient **jamais** ; le message rendu n'est ni stocké, ni journalisé, ni mis en attribut ; rien n'est envoyé au voyageur.
- Blueprint **Code ménage** ; le blueprint *Porte restée ouverte* gère niveau, raisons, rappels et logement.

### Corrigé

- **Code temporaire « Actif » alors qu'il n'existait pas chez Nuki** (cas réel : un code « Livreur » affiché *Actif* sans autorisation sur Nuki Web).
  Cause : le code était d'abord enregistré localement, puis envoyé ; si aucune serrure n'était configurée, ou si l'autorisation n'apparaissait jamais
  (attente de 60 s écoulée), la création était **marquée réussie sans trace dans les journaux**, et l'état « Actif » ne reposait que sur les dates locales.
  Maintenant : (1) création **refusée avant tout enregistrement** sans serrure (`temp_no_lock`) ; (2) si l'autorisation n'apparaît pas, **annulation complète**
  (suppression chez Nuki et trace locale) et erreur traduite `temp_not_synced`, avec un avertissement dans le journal **sans le code** ; les erreurs de l'API
  sont journalisées (statut HTTP seulement) ; (3) l'état est **recoupé avec les autorisations réelles** de Nuki : *En attente* pendant la fenêtre de synchronisation,
  *Erreur : non créé sur Nuki* sinon — jamais *Actif* ; (4) les codes « fantômes » déjà présents sont marqués en erreur au démarrage et à chaque cycle, avec
  une **réparation**, une notification (sans code), l'événement `nuki_accesxa_temp_code` de type `missing`, et un bouton **Réessayer** (action
  `nuki_accesxa.retry_temporary_code`) ou **Supprimer** dans la carte ; (5) la requête envoie aussi `remoteAllowed: false`.

### Modifié

- Manifeste : `categories: ["security_safety.locks_access"]` (catalogue / Marketplace de Home Assistant, avertissement de l'action HACS sinon).
- L'ancienne alerte « porte ouverte » par serrure est remplacée par la surveillance par maison (un seul chemin d'alerte, plus de doublon).
- Diagnostics : le texte du message d'accueil, les instructions et le Wi-Fi sont masqués.

## [0.12.1] — 2026-12-06

> 🇬🇧 **Released 2026-12-06 — two fixes for 0.12.0.** Startup no longer waits for the full Nuki sync: the first refresh only fetches
> authorizations and lock snapshots (in parallel) so entities can be created; code writes (and their up-to-60 s propagation wait),
> activity logs, iCal/calendars, account users and the weekly/battery background work run in a background task after setup or
> after `EVENT_HOMEASSISTANT_STARTED`. A connection error with no previous data raises `ConfigEntryNotReady`. Options menu titles
> (*Primary home features*, calendar preview, change property type) no longer use placeholders: Home Assistant's frontend does not pass them
> to menu titles (`renderMenuHeader`), which logged « The intl string context variable "property" was not provided ». Runtime values stay in
> the menu description, which is formatted correctly. An automatic test now checks placeholders against the flows, repairs,
> exceptions and entities, and forbids placeholders in menu titles.

### Corrigé

- **Démarrage trop long** : le contrôle d'intégrité de Home Assistant signalait que l'intégration mettait **64,5 s** à démarrer,
  et le journal « Waiting for integrations to complete setup ». Le premier cycle attendait le **sync complet**, y compris la
  création ou la suppression de codes Keypad et `async_wait_for_auth` (délai d'attente jusqu'à **60 s**), les journaux d'activité,
  l'iCal, les utilisateurs du compte et des appels API **séquentiels**. Désormais le démarrage ne fait que les lectures utiles
  aux entités (`GET /auth` et l'état des serrures, en parallèle) ; le reste part en **tâche de fond** (`entry.async_create_background_task`,
  ou après `EVENT_HOMEASSISTANT_STARTED` si Home Assistant n'a pas encore fini de démarrer). Une coupure de Nuki Web sans données
  précédentes remonte `ConfigEntryNotReady`.
- **Titres de menus d'options** : le frontend de Home Assistant n'applique **pas** les variables au titre d'un menu
  (`renderMenuHeader`), d'où l'erreur « The intl string context variable "property" was not provided to the string
  "Maison principale — {property}" ». Les titres de *Fonctions de la maison principale*, *Aperçu* du calendrier et
  *Changer le type du logement* n'ont plus de `{placeholder}` ; le nom du logement (et le nouveau type) restent dans la
  **description**, qui est bien interpolée. Un test vérifie automatiquement les placeholders de tous les flux, réparations,
  exceptions et entités, et interdit les variables dans les titres de menus.

## [0.12.0] — 2026-12-06

> 🇬🇧 **Released 2026-12-06 — four primary-home watch features** (all optional, off by default, labels and counters only, never a code or a name).
> (1) **Photo on every entry**: pick any Home Assistant camera (Frigate optional) and a delay; on each identified entry a snapshot is stored in a private folder with automatic retention
> (1–90 days), attached to the notification (companion app image), and shown as a thumbnail in the *History* card and the main card activity. Served only through an authenticated view or short-lived
> signed links (never `/config/www`); Frigate snapshot when available, otherwise `camera.snapshot`; the Frigate clip is not supported. (2) **Night security**: a per-home switch and window; at the start of the night
> the door is locked if it is unlocked and closed (never unlocked), or a "door open" alert is sent; alerts on every night entry (who, when, photo; family optional, silenceable per person) and a critical alert when the door
> stays open more than N minutes; `nuki_accesxa_night` event and a 🏠 blueprint. (3) **Weekly report**: configurable day/time (Sunday 19:00), entries per group/profile, care visits done/planned/missed, out-of-hours and night
> entries, temporary codes created/used, battery; notification, optional persistent notification, event, sensors, `send_weekly_report` service and a card section. (4) **Predictive battery**: linear-regression estimate of the
> lock's remaining days and replacement date over 30–90 days, reset on a battery swap, unknown with too little data; reminder N days before and a repair when critical. **The Keypad API gives only a critical flag (no percentage), so there is no Keypad estimate.**
> **Limits:** the Frigate clip is not supported (snapshot only, otherwise the camera); the night lock needs the door closed and never unlocks; the open-door alert needs a door sensor; the "media" storage makes photos visible in the media browser; rental guest stays are not recorded.

### Ajouté

- **Photo à chaque entrée** (maison principale, option, désactivée par défaut) : caméra au choix (toute entité `camera`, Frigate non obligatoire) et délai ; à chaque entrée identifiée (profil, famille, code temporaire, accès adopté,
  télécommande liée ; un accès inconnu seulement de nuit), instantané rangé dans un **dossier privé** (`<config>/nuki_accesxa_photos`, ou le dossier média au choix), **conservation** de 1 à 90 jours avec balayage automatique,
  jointe à la notification (`data.image`), **vignettes** dans l'historique et l'activité de la carte principale (administrateurs). Accès par une vue **authentifiée** ou un **lien signé** de courte durée, jamais par une adresse publique ;
  instantané **Frigate** s'il est disponible, sinon `camera.snapshot`. Service `delete_entry_photos` ; photos supprimées au retrait de l'intégration.
- **Sécurité de nuit** : interrupteur *Mode nuit* par maison (désactivé par défaut), plage (23:00–06:00) ; au début de la nuit, **verrouille** si la serrure est déverrouillée et la porte fermée (**jamais de déverrouillage**) ou alerte
  « porte ouverte » ; alerte à chaque entrée de nuit (qui, quand, photo ; famille facultative et silencieuse par personne) ; alerte **critique** si la porte reste ouverte plus de N minutes (détecteur de porte requis) ;
  événement `nuki_accesxa_night` ; blueprint 🏠 *Sécurité de nuit* (quatorze blueprints au total).
- **Bilan de la semaine** : jour et heure réglables (dimanche 19:00), entrées par groupe et par profil, visites de soin faites / prévues / manquées, entrées hors créneau et de nuit, codes temporaires créés et utilisés, batterie ;
  notification, notification persistante facultative, événement `nuki_accesxa_weekly_report`, capteurs *Bilan de la semaine* et *Entrées (7 jours)*, service `send_weekly_report`, section dans la carte principale.
- **Batterie anticipée** : historique du pourcentage de la serrure, régression linéaire sur 30 à 90 jours, capteurs *jours restants (estimé)* et *remplacement estimé*, remise à zéro au changement de pile, inconnu avec trop peu de données ;
  rappel N jours avant (événement `nuki_accesxa_battery_forecast`) et réparation « batterie critique » (serrure et Keypad).
- Options → *Fonctions de la maison principale* : *Photo à chaque entrée*, *Sécurité de nuit*, *Bilan de la semaine*, *Batterie anticipée* ; cartes (principale, historique, vue d'ensemble : pastilles nuit, photos, batterie) ;
  français et anglais complets ; diagnostics : comptages seulement (caméra et personnes silencieuses masquées).
- Tests : règles pures (`tests/test_homewatch.py`) et banc Home Assistant (`tests_ha/test_ha_watch.py` : entrées, photos, vue authentifiée, rétention, nuit, bilan, batterie, options, confidentialité).
- Captures (données fictives) : `docs/images/veille-photos-nuit-bilan-light.png`, `…-dark.png`, `historique-photos-light.png`.

### Limites

- Le **Keypad** n'a pas de pourcentage dans l'API Nuki : seul l'indicateur *critique* est suivi (pas d'estimation pour le Keypad).
- Le **clip vidéo Frigate** n'est pas repris : instantané Frigate, sinon `camera.snapshot`.
- Le verrouillage de nuit n'a lieu que **porte fermée** et ne déverrouille jamais ; l'alerte « porte ouverte trop longtemps » exige un détecteur de porte.
- Les photos sont **facultatives** ; le stockage « média » les rend visibles dans le navigateur de médias de Home Assistant. Les séjours de voyageurs ne sont pas enregistrés ; les réglages de batterie viennent de la première maison principale de la serrure.

## [0.11.0] — 2026-12-06

> 🇬🇧 **Released 2026-12-06 — four primary-home features.** (1) **Children coming home**: pick the children and an expected return time per weekday with a grace
> period; a return is recognised from their Keypad code, fingerprint, fob or app (or their presence as a fallback), fires `nuki_accesxa_child_home`
> and a notification, and a single `nuki_accesxa_child_late` alert is sent when they are not home in time (days off skipped via an entity); *home today* /
> *last return* entities per child. (2) **Lock when everyone has left**: after a configurable delay with family presence at zero, an unlocked lock is locked
> (never unlocked), unless the door is open (alert instead) or a visitor is estimated inside; one switch per home, off by default. (3) **One-click temporary
> code**: `create_temporary_code` (30 min to 1 day, local label, optional single use = short window deleted at first pass) returns the code **only to an
> administrator**, shown once in the card with copy / share, `NA-TMP-` name, automatic deletion at expiry, first-use notification, actionable "Create a 2 h
> code" button from the doorbell blueprint. (4) **Vacation mode**: one switch per home suspends (never deletes) non-family profile codes and adopted Keypad codes except a
> keep list, optional dates, preview + confirmation, exact restoration, badge, state kept across restarts, batched changes that respect the 5-per-hour guard. Options
> UI, cards, 2 blueprints (🏠), FR/EN, tests and docs included. No code or name in states, attributes, events, logs, notifications or diagnostics.
> **Limits:** Nuki has no single-use code (short window + deletion at the first pass read from the log); a visitor's presence is an estimate; return times are shared by a
> home's children; adopted accesses in vacation mode need the existing-authorizations option and follow the 5-changes-per-hour guard (large sets take hours).

### Ajouté

- **Retour des enfants** (maison principale) : Options → *Fonctions de la maison principale* → *Retour des enfants* (enfants = entités `person`, heure de retour
  attendue par jour de semaine, tolérance, entité « ignorer » ou « jour travaillé », cibles de notification). Un retour est reconnu par le **code Keypad,
  l'empreinte, la télécommande ou l'appli** rattachés à la personne, à défaut par sa **présence** ; un passage du matin n'est pas un retour. Événements
  `nuki_accesxa_child_home` / `nuki_accesxa_child_late`, notifications (boutons **Marquer rentré** et **OK** sur l'appli mobile), `binary_sensor` *rentré(e)
  aujourd'hui*, `sensor` *dernier retour*, service `mark_child_home`.
- **Verrouillage quand tout le monde est parti** : après le délai choisi avec la famille à zéro, une serrure déverrouillée est **verrouillée** (jamais déverrouillée) ;
  **porte ouverte** : pas de verrouillage, alerte « porte restée ouverte » (bouton **Verrouiller maintenant**) ; option : ne pas verrouiller si une personne de passage est
  estimée à l'intérieur ; présence inconnue : jamais de verrouillage. `switch` *Verrouillage auto* par maison (éteint par défaut), événement `nuki_accesxa_auto_lock`.
- **Code temporaire en un clic** : services `create_temporary_code` (30 min, 1 h, 2 h, 4 h, 1 jour ; libellé local ; usage unique = fenêtre ≤ 2 h supprimée au premier passage constaté) et
  `delete_temporary_code`. Nom Nuki `NA-TMP-…`, **suppression automatique** à l'échéance (+ 2 min), plafond souple de 190 codes respecté, notification au premier usage.
  Le **code n'est renvoyé qu'à un administrateur** (option d'affichage des codes) ; la carte l'affiche une fois (copier / partager) puis l'efface. `sensor` *Codes temporaires* (nombre).
  Le blueprint *Sonnerie* propose le bouton **Créer un code 2 h** (notification actionnable, sans code).
- **Mode vacances** : `switch` par maison et service `set_vacation_mode` (dates facultatives, `include_family`, liste à garder, `dry_run`). **Suspend sans supprimer** les profils non familiaux et les codes
  Keypad **adoptés** (les accès non adoptés ne sont jamais touchés), **rétablit exactement l'état précédent** à la fin, conserve son état au redémarrage, traite les accès adoptés **par lots** dans la
  limite de **5 modifications par heure** (la carte annonce le délai), badge dans la carte et la vue d'ensemble, événement `nuki_accesxa_vacation`.
- **Cartes** : section *Retour des enfants*, *Verrouillage automatique*, *Code temporaire* (boîte de dialogue, code affiché une fois, copier, partager, liste, suppression) et *Mode vacances*
  (confirmation avec aperçu) dans la carte principale (option `show_care`) ; badges et pastilles dans la vue d'ensemble. Réponse WebSocket `overview` enrichie (`care`) sans aucun code.
- **Blueprints** (🏠) *Retour des enfants* et *Verrouillage automatique à la sortie* ; *Sonnerie* : proposition d'un code temporaire (maison principale). Treize blueprints au total.
- Options : *Cibles des notifications* par maison (services `notify.*`), français et anglais complets ; diagnostics : enfants, cibles de notification, accès à garder et horaires masqués.
- Tests : règles pures (`tests/test_homecare.py`) et banc Home Assistant (`tests_ha/test_ha_care.py` : codes temporaires, mode vacances et garde-fou, verrouillage, enfants, entités, WebSocket, options, diagnostics).

### Limites

- Nuki n'a **pas de code à usage unique** : l'usage unique est une fenêtre courte suivie d'une suppression au premier passage lu dans le journal (au rythme du sondage, presque en temps réel avec les webhooks).
- La présence d'une personne de passage est une **estimation** ; les horaires de retour sont communs aux enfants d'une maison.
- Mode vacances : les accès adoptés exigent l'option *Autoriser … les autorisations existantes* et suivent le garde-fou de 5 modifications par heure (un grand nombre d'accès prend plusieurs heures) ;
  le jour de fin est celui du **retour** (rétabli à minuit).

## [0.10.1] — 2026-12-06

> 🇬🇧 **Released 2026-12-06 — fixes for 0.10.0.** The "Primary home" / "Rental" label now applies to **home devices only**: the Nuki Web account device reads
> "Nuki Web account" and each lock shows its real model (e.g. "Smart Lock Pro (5th gen)", model id `smartlock_5`, with firmware and hardware
> versions), all translated; existing devices are relabelled at startup. In *Change a property's type* the **current type is preselected**, and
> choosing it again is a plain information message (nothing changes), no longer an error.

### Corrigé

- **Libellés des appareils** : « Maison principale » / « Location » ne qualifient plus que les appareils **logement**. L'appareil du compte indique
  « Compte Nuki Web » (`model_id` `nuki_web_api`) ; chaque serrure indique son vrai modèle (« Smart Lock Pro (5e gén.) », `model_id` `smartlock_5`,
  avec les versions du micrologiciel et du matériel). Libellés traduits (français / anglais) ; les appareils existants sont **remis à jour au
  démarrage** (modèle, `model_id`, versions), y compris un registre déjà faussé.
- **Changer le type d'un logement** : le **type actuel est présélectionné** (avant, le type opposé l'était et un simple « Valider » aurait basculé le
  logement). Valider sans changer affiche une **information** (« déjà en … : rien n'a été modifié »), plus une erreur.

## [0.10.0] — 2026-12-06

> 🇬🇧 **Released 2026-12-06 — a real primary-home mode.** A primary home no longer looks like a rental: no stays, guests or bookings; instead family
> presence (from `person` entities), "someone home", last opened by / at, one presence per member, groups Family / Carers / Friends /
> Services with today's planned visits, last passage, missed visits and out-of-slot passages, an **Access plan** (month and week) instead
> of the stays calendar, optional notifications (off by default), quick actions (suspend / resume, extend by N days). The card follows the
> profiles attached to the selected home, created or adopted (adopted ones are full profiles in their group). Clear separation of the two
> types (badge, device model, entities, blueprints tags, overview grouping); switching type is in Options → *Change a property's type*,
> with registry migration. Note: switching a home to primary removes the guest codes the integration created for stays (they are deleted
> on the next cycle; the confirmation step says so).

### Ajouté

- **Maison principale** : entités *Présence famille*, *Quelqu'un à la maison*, *Dernière ouverture par* / *à*, une présence par membre
  (entités `person`, liste *Membres de la famille*), *Planning des accès* (calendrier). Aucune entité de location (Occupation, Prochaine
  arrivée, Arrivée réelle, Séjour en cours, Occupé, Réservations) n'est créée, et celles qui existaient sont **retirées du registre**.
- **Carte principale** : badge « Maison principale » / « Location » (icône et couleur propres), groupes Famille / Soignants / Amis / Services,
  *Visites prévues aujourd'hui*, présence (famille : entité `person` ; autres : estimée d'après le journal), dernier passage, visites du
  jour et de la semaine, visites manquées, passages hors créneau, œil du code, actions rapides (suspendre / reprendre, prolonger de 1 ou 7
  jours). La carte suit **les profils rattachés à la maison choisie** (créés ou adoptés) ; un groupe vide est masqué ; les accès existants non
  rattachés sont dans une liste repliée.
- **Planning des accès** : la carte calendrier (`mode: auto|stays|plan`, `property`) et l'entité `calendar` remplacent les séjours pour une maison
  principale : créneaux récurrents par groupe (couleurs), passages réels, visites manquées (✗), hors créneau (⚠) ; vues mois et semaine.
  Commande WebSocket `nuki_accesxa/access_plan`.
- **Changer le type d'un logement** (Options → *Changer le type d'un logement*), avec confirmation et migration du registre ; le type est demandé
  **en premier** à la création, avec une explication.
- **Notifications facultatives** (désactivées par défaut) : arrivée / départ d'un membre, passage hors créneau, visite manquée
  (*Alertes de la maison*) ; événements `nuki_accesxa_family_presence` et `nuki_accesxa_household_alert` (sans code ni nom Nuki).
- Service `extend_profile_access` (administrateur) ; blueprints *Arrivée ou départ d'un membre de la famille* et *Visite manquée ou passage hors
  créneau* ; chaque blueprint porte une étiquette 🏠 Maison principale / 🧳 Location / 🔑 Tous types.
- Vue d'ensemble : maisons principales d'abord, badge de type, résumé famille et groupes.

### Modifié

- **Passer une location en maison principale supprime les codes voyageurs créés par l'intégration** (au cycle suivant ; l'étape de confirmation le
  rappelle et indique leur nombre). Les profils et les accès existants ne changent pas.
- Le modèle de l'appareil indique « Maison principale » ou « Location » ; une maison principale ne lit plus aucune réservation.
- Un accès adopté apparaît dans la carte de sa maison comme un profil complet (plus dans la liste « importés / à adopter »).

## [0.9.0] — 2026-12-06

> 🇬🇧 **Released 2026-12-06.** New overview card (`nuki-accesxa-overview-card`) with a 7/14-day timeline per property and a Status tab
> (last sync, polling, Nuki API usage, codes vs the 190/200 limit, webhooks, pending rotations, errors, repairs, a
> "Synchronise now" button that only calls `refresh`). Guided import in the options (attach a calendar or iCal URL to an
> existing rental, read-only test and preview of the next stays by dates only). **Reveal a Keypad code on demand** (eye
> button, administrators only, 30 s with a copy button, never in states/attributes/events/logs/diagnostics; option on by
> default). Stale devices are removed. A real bug fixed: a rental with a stay crashed its calendar entity (`tr()` argument
> clash). 31 Home Assistant tests (notifications and events with a fake calendar, flows, reauth, WebSocket, reveal) and an
> honest quality-scale update: Silver is **not** reached (coverage 74% vs 95%), `stale-devices` (Gold) is done.

### Ajouté
- **Carte « Vue d'ensemble »** `nuki-accesxa-overview-card` : tous les logements d'un coup d'œil (occupé ou libre, prochaine
  arrivée et départ, créneaux de ménage, **frise de 7 ou 14 jours**, serrure, porte, batterie, codes Keypad face à la
  limite), éditeur visuel, français / anglais, thèmes clair et sombre, couleur d'accent. Aucun code ni nom de voyageur.
- **Page « Statut »** (onglet de cette carte, commande WebSocket `nuki_accesxa/status`) : dernière synchronisation,
  intervalles, consommation de l'API Nuki (par minute et par heure, refus 429), codes face à 180 / 190 / 200, webhooks,
  rotations en cours, erreurs (catégorie seulement) et réparations ; bouton **Synchroniser maintenant** (administrateurs,
  action `refresh` uniquement).
- **Import guidé** (*Options → Rattacher un calendrier / une URL iCal*) : choix du logement, de la source, **test en lecture
  seule** puis **aperçu** (nombre de séjours, dates, nuits ; jamais de nom) avant de rattacher ; sources illisibles ou déjà
  rattachées refusées.
- **Afficher un code à la demande** : bouton œil (séjour en cours, accès existants importés, onglet Autorisations), action
  `reveal_code` réservée aux utilisateurs administrateurs (refusée aux automatisations), lecture fraîche chez Nuki, affichage
  30 s avec bouton **Copier**, puis masquage. Option **« Autoriser l'affichage des codes (administrateurs) »**, activée par
  défaut ; désactivée, le bouton disparaît et `get_code` / `reveal_code` sont refusés. Le code n'est jamais dans un état, un
  attribut, un événement, un journal ni les diagnostics.
- **Appareils périmés** : retirés du registre au chargement ; suppression manuelle autorisée seulement pour un appareil
  qui n'est plus dans la configuration.
- **Compteurs d'appels API** en mémoire (`apistats.py`), modules `reservations.py`, `preview.py`, `status.py`.
- **Tests** : 31 tests Home Assistant (notifications et événements d'arrivée / de départ en français et en anglais avec un
  faux calendrier, séjour en cours au démarrage, calendrier injoignable, iCal, assistants de configuration, réauth,
  reconfiguration, import guidé, WebSocket, appareils périmés, révélation des codes) et 17 tests purs.
- **`docs/HACS_DEFAULT_SUBMISSION.md`** : liste de contrôle des critères d'inclusion de HACS et texte de PR prêt à coller
  (aucune PR ni fork ouverts).

### Corrigé
- **Entité calendrier d'un logement en location avec un séjour** : `tr(lang, "ref", key=…)` levait un `TypeError`
  (paramètre `key`) ; la fonction accepte désormais le nom de message en positionnel seulement.

### Modifié
- `quality_scale.yaml` réécrit honnêtement avec les mesures : 44 done / 4 todo / 6 exempt ; **Silver non atteint**
  (`test-coverage` : 74 % mesurés pour 95 % exigés ; `config-flow-test-coverage` ~63 %), `stale-devices` (Gold) fait.

## [0.8.0] — 2026-12-06

> 🇬🇧 **Fully bilingual French / English.** Every user-facing text now has a French and an English version:
> notifications and calendar events follow Home Assistant's language, cards format dates with the HA locale (and 12/24 h),
> blueprints are bilingual with a language input, English README / API coverage / contributing / security, bilingual issue
> templates. Also: several properties on one lock (documented + one-time warning), automatic registry cleanup of removed
> properties and locks, a guided "calendar unreachable" repair, a full Home Assistant test bench (`tests_ha`) and a
> bilingualism test suite (`tests/test_i18n.py`).

### Ajouté
- **Interface entièrement bilingue français / anglais** : notifications (arrivée, départ, code créé, passages, porte,
  tentatives refusées, nouvelle autorisation) et textes des événements du calendrier suivent la **langue de Home
  Assistant** (anglais par défaut pour les autres langues) ; nouveaux textes dans `messages.py`.
- **README en anglais** ([README.en.md](README.en.md)) avec sélecteur de langue en tête des deux README ; `info.md`,
  `docs/API_COVERAGE.en.md`, `SECURITY.md` et `CONTRIBUTING.md` bilingues ; modèles de tickets et de PR bilingues.
- **Blueprints bilingues** (neuf) : noms, descriptions et entrées « FR / EN », entrée *Langue du message* (français par
  défaut) et textes générés dans les deux langues ; message d'accueil : introduction et conclusion par défaut localisées.
- **Cartes** : dates et heures formatées avec la **région** de Home Assistant et le format 12 h / 24 h du profil ;
  erreurs du code d'accès traduites ; enregistrement des cartes (nom et description) bilingue.
- **Plusieurs logements sur une même serrure** : avertissement (une seule fois, validation à nouveau pour confirmer) à la
  création ou à la modification d'un logement quand une serrure est déjà utilisée ; section dédiée du README.
- **Réparation guidée « Calendrier injoignable »** : bouton *Corriger* qui permet de choisir un autre calendrier ou une
  autre URL iCal pour le logement, puis recharge l'intégration (dépendance `repairs`).
- **Nettoyage du registre** : les entités d'un logement ou d'une serrure retirés de la configuration sont supprimées au
  rechargement (en plus des profils retirés), module pur `hygiene.py`.
- **Banc de test Home Assistant complet** (`tests_ha/`, `pytest-homeassistant-custom-component`, serveur Nuki simulé) :
  assistant de configuration, démarrage et déchargement, nettoyage du registre, assistant de réparation, avertissement de
  serrure partagée ; nouveau job `ha-tests` de la CI.
- **Tests de bilinguisme** (`tests/test_i18n.py`) : parité et espaces réservés des traductions, dictionnaires des cartes,
  détection de textes en dur dans les cartes JS et le Python (`tests/i18n_scan.py`), blueprints bilingues et gabarits
  Jinja valides, documentation, modèles de tickets et résumés anglais du CHANGELOG.

### Modifié
- Messages techniques des erreurs de validation et du journal en anglais (les messages affichés restent traduits).
- Descriptions des champs `weekdays` et `notify` des services `create_profile` / `update_profile` (étaient vides).
- Libellé « pas de Keypad » des serrures du formulaire de configuration, selon la langue de Home Assistant.
- `requirements_test.txt` : `jinja2` ; nouveau `requirements_test_ha.txt`.

## [0.7.0] — 2026-12-06

> 🇬🇧 Existing Nuki accesses (Keypad codes with fingerprints, app accounts, remotes, NFC badges) appear as read-only imported profiles, can be adopted locally and have a usage history; HACS now installs from the release zip.

### Ajouté
- **Accès existants importés comme profils** : les codes Keypad (avec leurs empreintes), comptes de l'appli, télécommandes
  et badges NFC déjà créés chez Nuki apparaissent dans la liste des profils de la carte principale (nom pour les
  administrateurs, type, empreintes, planning, état, dernier passage) et comme capteurs *Accès existant …*. Lecture seule.
- **Adopter** un accès existant (bouton de la carte ou service `adopt_authorization`) : type de profil et/ou personne HA,
  stocké uniquement dans Home Assistant (jamais renommé ni recréé chez Nuki).
- **Historique** des accès importés (journal Nuki par `authId`, ou avancement de `lastActiveDate`), dans la carte historique
  pour les administrateurs.
- Option *Afficher les accès Nuki existants comme profils* (activée par défaut) ; carte : `show_imported`.
- Installation HACS depuis le fichier `nuki_accesxa.zip` joint à chaque release (`zip_release`) : les téléchargements
  sont comptés dans les statistiques GitHub.

### Sécurité
- Les accès adoptés sont exclus de tous les plans de suppression de la rotation (garde-fou en plus du préfixe `NA-`).

## [0.6.0] — 2026-12-06

> 🇬🇧 Nuki webhooks for real time (needs an Advanced API integration, otherwise polling), automatic cleaning slots between stays, Nuki Opener support (Ring to Open, doorbell, optional actions) and per-property device selection for profile codes.

### Ajouté
- **Temps réel par webhooks Nuki** (option, désactivée par défaut) : récepteur Home Assistant (`webhook`, identifiant
  aléatoire, POST seulement) exposé par un **cloudhook Nabu Casa** si un abonnement est actif, sinon par l'URL externe
  HTTPS ; enregistrement `PUT /api/decentralWebhook` (`DEVICE_STATUS`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`) ;
  chaque message est vérifié (`X-Nuki-Signature-SHA256`, HMAC-SHA256) avant traitement ; `DEVICE_STATUS` met à jour l'état
  sans appel API, les autres déclenchent une relecture ciblée ; sondage de fond allongé à 30 min tant que le canal vit
  (repli automatique après 26 h de silence). Mode manuel (secret saisi). Capteur diagnostic « Webhooks Nuki » (statut,
  dernier message, compteurs), réparation « non autorisé », retrait à la désactivation et à la suppression de l'entrée.
  **Limite Nuki** : l'enregistrement exige le scope OAuth `webhook.decentral` (Nuki Advanced API) ; un simple jeton d'API
  reçoit 401 et l'intégration reste en sondage.
- **Ménage entre séjours** : par logement, un profil (en général Ménage, `NA-MEN-…`) reçoit automatiquement un créneau du
  départ (+ délai) à l'arrivée suivante, borné par une heure de fin au plus tard et une durée maximale ; sans séjour
  suivant, rien ou une durée par défaut. Créneaux en vert dans la carte calendrier, passages marqués dans l'historique,
  `turnover: true` dans `nuki_accesxa_code_created` et option *Ménage entre séjours* du blueprint Message d'accueil pour
  prévenir l'agent d'entretien.
- **Nuki Opener** (type 2) : états (en ligne, Ring to Open, mode continu, fin du RTO), sonnerie depuis le journal
  (action 224, suppression de sonnerie, source), événement `nuki_accesxa_ring`, blueprint *Sonnerie*, `binary_sensor`
  Ring to Open et Mode continu, tuile Opener et boutons dans la carte principale ; actions RTO / mode continu / gâche
  électrique (service `opener_action`, interrupteurs, bouton) **derrière l'option « Actions Opener »** (désactivée par
  défaut). Une ouverture au Keypad de l'Opener compte comme arrivée réelle / passage de profil. Libellé « (Opener) » dans
  la configuration.
- **Appareils des profils** : par logement, choix des serrures / Opener qui reçoivent les codes de profils (défaut : tous) ;
  les codes de profils sont retirés des appareils non retenus.
- Client API : `async_opener_action`, `async_get_decentral_webhooks`, `async_create_decentral_webhook`,
  `async_delete_decentral_webhook`. Plateforme `button`.
- Tests : messages signés simulés (valide, falsifié, sans en-tête, trop gros), décodage des fonctions, cadence, appels API
  (faux serveur), créneaux de ménage, Opener (instantané, journal, arrivée).

### Modifié
- `lock_action` et l'entité `lock` refusent un Opener (les codes d'action n'y ont pas le même sens).
- L'Opener n'expose plus de pourcentage de batterie (alimentation par l'interphone).
- Manifeste : dépendance `webhook`, `after_dependencies: cloud`.

## [0.5.0] — 2026-12-06

> 🇬🇧 Door sensor support (open / left open / open while locked alerts) and Nuki Fob remotes as their own category with last-use sensors.

### Ajouté
- **Détecteur de porte** (accessoire Nuki Door Sensor ou intégré au Smart Lock Pro 5) : `binary_sensor` porte
  (`device_class: door`, activé par défaut), capteur diagnostic de l'état détaillé, capteur « porte ouverte depuis »,
  `binary_sensor` batterie du détecteur critique, `binary_sensor` diagnostic « porte ouverte alors que verrouillée ».
  Événements `nuki_accesxa_door_left_open` (une fois par période d'ouverture, seuil réglable, 5 min par défaut) et
  `nuki_accesxa_door_locked_open`, problèmes de réparation, blueprints correspondants. Tant que la porte est ouverte,
  le sondage passe à l'intervalle d'arrivée. Les événements de porte (ouverte, fermée, restée ouverte) figurent dans le
  journal de la carte principale et dans la carte historique (icône porte, couleur d'alerte si ouverte / ouverte et
  verrouillée).
- **Télécommande Nuki Fob** (type 2) : catégorie distincte des badges NFC, capteur de comptage, capteur par télécommande
  (dernier usage, activée, profil lié), icône `mdi:remote` dans l'onglet Autorisations. Événement `nuki_accesxa_fob_used`
  et blueprint (scène ou arrivée). Service `link_fob` pour lier une télécommande à un profil, **en local seulement**.
  Les appuis connus apparaissent dans le journal et l'historique.

### Précisé
- L'API Web n'a ni ressource « door sensor » ni appairage de Fob (à faire sur la serrure). Pas de batterie de Fob.
  Pas d'écriture de sensibilité, d'activation du détecteur ou du délai « porte restée ouverte » (seuls `autoLock` et
  `fobAction1/2/3` restent accessibles via `set_lock_config`). Un `trigger` 2 sans `authId` est un *bouton*, pas une
  télécommande. L'ouverture de porte sans déverrouillage correspondant n'est pas alertée (souvent une sortie normale) :
  seul l'état « ouverte et verrouillée » l'est. Sur une installation déjà présente, le `binary_sensor` porte resté
  désactivé dans le registre des entités n'est pas réactivé automatiquement.

## [0.4.0] — 2026-12-06

> 🇬🇧 All lock authorizations are displayed (app accounts, Keypad codes, fingerprints, remotes, NFC badges), an *Authorizations* tab, refused-attempt and unmanaged-authorization alerts, Assist summary sensor, blueprints and a history card.

### Ajouté
- **Toutes les autorisations de la serrure** (et plus seulement les codes `NA-`) : comptes de l'appli (type 0),
  codes Keypad (13), empreintes, télécommandes et badges NFC (types 2 et 5), autres types, plus les utilisateurs du
  compte Nuki Web (`GET /account/user`, e-mail masqué, au plus une lecture par heure, liste vide sans erreur si la portée manque).
  Les **empreintes** ne sont exposées par l'API que comme propriété `fingerprints` d'un code Keypad : l'intégration en donne le
  nombre et les noms (locaux) ; documenté dans la FAQ et dans la carte.
- **Capteurs** par serrure : *Comptes de l'appli*, *Codes Keypad (tous)*, *Empreintes*, *Télécommandes et badges NFC*
  (comptage par catégorie, liste en attribut sans code) ; le capteur *Autorisations* gagne `by_category`, `existing` et des
  champs (origine, état, dernier usage, planning, accès à distance, nombre d'empreintes).
- **Onglet « Autorisations »** dans `nuki-accesxa-card` (administrateurs) : icône par type, origine (Nuki Accès XA ou existante),
  état, dernier usage, planning, nombre d'empreintes, filtres (catégorie, origine, état, recherche), utilisateurs du compte Nuki Web ;
  actions activer / désactiver / supprimer **une** autorisation existante après une boîte de dialogue de confirmation, jamais en lot.
  Nouvelle commande WebSocket `nuki_accesxa/authorizations` (administrateurs seulement, sans aucun code).
- **Option « Autoriser … les autorisations existantes »** (éteinte par défaut) : active les actions de la carte et des
  **interrupteurs** par autorisation existante, avec `confirm_unmanaged`, au plus 5 modifications par heure et erreurs traduites.
- **Journal d'activité attribué** : `actor_name` (nom de l'autorisation existante, local, selon l'option d'affichage des noms, vide
  pour un non-administrateur et pour les codes gérés) et acteur `fingerprint` (source 2) dans les événements et la carte.
- **Capteur « Résumé (Assist) »** par serrure : phrase courte en français ou en anglais (état, porte, batterie, occupation, nombre d'accès).
- **Réparation « limite de codes bientôt atteinte »** dès 180 codes Keypad (avant le blocage à 190).
- **Blueprints** (`blueprints/automation/nuki_accesxa/`) : batterie faible (serrure et Keypad), message d'accueil avec adresse et liens
  Google Maps / Waze / Plans, rappel avant la fin d'un profil d'accès, **tentatives Keypad refusées**, **nouvelle autorisation hors intégration**.
- **Codes Keypad refusés** : l'événement `nuki_accesxa_invalid_code` part à chaque refus (état journal 224 code, 225 empreinte, 226 badge NFC ;
  aucun code saisi). Comptage glissant (seuil et fenêtre réglables, 3 refus / 10 min par défaut) : au franchissement, notification et
  problème de réparation. Blueprint avec seuil, fenêtre et délai anti-répétition.
- **Autorisation créée hors de l'intégration** : les identifiants déjà présents sont mémorisés au premier cycle (aucune alerte). Ensuite,
  toute nouvelle autorisation non `NA-` émet `nuki_accesxa_unmanaged_auth_created` (type, catégorie ; nom seulement si l'option d'affichage
  est active), une notification persistante et un problème de réparation. Blueprint d'alerte.
- **Carte « Historique des accès »** (`nuki-accesxa-history-card`) : éditeur visuel (logement, profil ou tous), frise des passages avec
  date, heure, intervenant, type et méthode (code Keypad / empreinte / appli), filtres (méthode, période), thèmes clair et sombre, fr/en.
- Tests : catégories et comptages, absence de code et de noms, utilisateurs masqués, attribution du journal, phrases Assist,
  redaction des diagnostics, validité des blueprints, garde-fous de la carte et de la commande WebSocket, alertes (fenêtre, premier cycle, codes masqués).

### Modifié
- Diagnostics : masquage ajouté pour `actor_name`, `fingerprint_names`, `email_masked`, `accountUserId`, `profile_key`.
- Documentation : README (autorisations, FAQ empreintes et alertes, blueprints, quatrième carte), `docs/API_COVERAGE.md`.

## [0.3.1] — 2026-12-05

> 🇬🇧 Original icon and logo, GitHub Actions upgrades.

### Ajouté
- Identité visuelle : icône et logo originaux (face de serrure connectée + clavier, orange et noir) dans
  `custom_components/nuki_accesxa/brand/`, aux tailles officielles Home Assistant 2026.3 (`icon.png` 256×256,
  `icon@2x.png` 512×512, `logo.png` / `dark_logo.png` et variantes `@2x`, fond transparent). L'icône orange
  reste lisible en thème clair et sombre (pas de `dark_icon` distinct). Logo aussi dans `docs/images/logo.png`
  (README et info.md). Aperçu social GitHub `docs/images/social-preview.png` (1280×640), à déposer dans les
  paramètres du dépôt.

### Modifié
- CI : `actions/checkout` v4 → v7, `actions/setup-node` v4 → v7, `actions/setup-python` v5 → v7.

## [0.3.0] — 2026-12-05

> 🇬🇧 Property type chosen per property (main residence or rental), access profiles (cleaning, doctor, nurse, caretaker, friends, family, custom), Family profile with one code per person, address and location per property.

### Ajouté
- **Type de logement choisi dès le début du flux, par logement** : *Résidence principale* (profils d'accès récurrents)
  ou *Résidence en location* (séjours des voyageurs depuis un calendrier, plus les mêmes profils). Pour des types
  différents par serrure, créer un logement par serrure.
- **Profils d'accès** : ménage, médecin, infirmière, gardien, amis, famille, personnalisé. Jours de la semaine,
  plage horaire, dates de début/fin optionnelles, planification optionnelle depuis un calendrier Home Assistant,
  activation / suspension (`enabled=false`, code conservé) / suppression via les options, les services et un
  `switch` par profil. Codes Keypad créés automatiquement ; noms Nuki `NA-MEN-`, `NA-MED-`, `NA-INF-`, `NA-GAR-`,
  `NA-AMI-`, `NA-FAM-`, `NA-PER-`, `NA-VOY-` + 8 caractères hexadécimaux, sans aucun nom de personne.
- **Profil Famille** : personnes Home Assistant liées (`person.*`), un code par membre, passage attribué localement
  à la personne, notification optionnelle sur son téléphone (`notify.mobile_app_*` déduit de la personne).
- Passage d'un profil : dernier passage, historique local (200 entrées), événement `nuki_accesxa_profile_access`,
  notification.
- **Emplacement** : adresse et coordonnées par logement (`zone.home` par défaut pour une résidence principale) ;
  liens Google Maps, Waze et Apple Plans.
- Services : `get_access_info`, `create_profile`, `update_profile`, `delete_profile`, `set_profile_enabled`,
  `list_profiles`, `get_profile_history` ; `get_code` renvoie aussi l'emplacement.
- Événements : `nuki_accesxa_code_created` ; bloc `location` dans `arrival`, `departure`, `guest_arrived`.
- Entités : `sensor` de statut par profil, `switch` d'activation par profil.
- Cartes : intervenants (statut, dernier passage, bouton suspendre / activer) et section carte repliable dans la
  carte principale ; créneaux des profils dans une couleur distincte dans la carte calendrier ; nouvelle carte
  `nuki-accesxa-map-card` (Leaflet chargé à la demande, éditeur visuel).
- Tests : 114 tests (profils, emplacement, activité, autorisations, correspondances Nuki, client API, cohérence
  du paquet et des traductions, syntaxe des cartes JS, recherche de données privées).
- `quality_scale.yaml` (auto-évaluation), `mypy.ini` (strict, non exécuté en CI), `docs/API_COVERAGE.md`.
- `manifest.json` : `connectivity: ["cloud"]` (filtre du Marketplace).

### Modifié
- Liste d'options : le rechargement passe par `OptionsFlowWithReload` (plus d'écouteur de mise à jour, conformément
  à la dépréciation de HA 2026.6).
- Le nom d'un code voyageur devient `NA-VOY-<clé>` ; l'ancien format `NA-<clé>` est toujours reconnu.
- Un logement « résidence principale » n'exige aucun calendrier.

## [0.2.0] — 2026-12-05

> 🇬🇧 Activity log, actual arrival, status sensors, optional `lock` entity, full Nuki Web API coverage through services, first cards and Home Assistant best practices.

### Ajouté
- Journal d'activité Nuki : événements `nuki_accesxa_activity`, arrivée réelle (`nuki_accesxa_guest_arrived`),
  capteur « Arrivée réelle ».
- Capteurs d'état (serrure, porte, batterie, mode, serveur, firmware, matériel, dernière activité, configuration,
  autorisations, compte) et capteurs binaires (en ligne, batterie critique, Keypad critique, en charge, porte).
- Entité `lock` optionnelle (désactivée par défaut : la serrure est peut-être déjà pilotée par Matter).
- Couverture de l'API Nuki Web par services (`docs/API_COVERAGE.md`).
- Cartes `nuki-accesxa-card` et `nuki-accesxa-calendar-card`.
- Pratiques Home Assistant : `runtime_data` typé, `async_forward_entry_setups`, `has_entity_name`,
  `translation_key`, `icons.json`, exceptions traduites, flux reauth / reconfigure, diagnostics masqués,
  réparations, services dans `async_setup`.
- CI : hassfest, validation HACS, tests ; modèles de tickets et de PR en français, Dependabot, `FUNDING.yml`.

## [0.1.0] — 2026-12-05

> 🇬🇧 First release: one Keypad code per stay, created before arrival and deleted at departure, from a Home Assistant calendar or an iCal URL, with a 190-code safeguard.

### Ajouté
- Première version : un code Keypad par séjour, créé avant l'arrivée et supprimé au départ ; calendrier Home
  Assistant ou URL iCal ; garde-fou de 190 codes ; événements d'arrivée et de départ.
