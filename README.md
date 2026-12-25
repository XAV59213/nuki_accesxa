**🇫🇷 Français** · [🇬🇧 English](README.en.md) · [🇩🇪 Deutsch](README.de.md) · [🇮🇹 Italiano](README.it.md) · [🇳🇱 Nederlands](README.nl.md)

![Nuki Accès XA — bannière](docs/images/banner.jpg)

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz) [![Quality Scale auto-évaluation](https://img.shields.io/badge/Quality%20Scale%20(auto%C3%A9valuation)-48%20done%20%2F%200%20todo%20%2F%206%20exempt-blue)](custom_components/nuki_accesxa/quality_scale.yaml) [![Release](https://img.shields.io/github/v/release/XAV59213/nuki_accesxa?label=release)](https://github.com/XAV59213/nuki_accesxa/releases/latest) [![Downloads](https://img.shields.io/github/downloads/XAV59213/nuki_accesxa/total)](https://github.com/XAV59213/nuki_accesxa/releases) [![Hassfest](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/hassfest.yaml?branch=main&label=Hassfest&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/hassfest.yaml) [![HACS validation](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/validate.yaml?branch=main&label=HACS%20validation&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/validate.yaml) [![Tests](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/tests.yaml?branch=main&label=Tests&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/tests.yaml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Version](https://img.shields.io/badge/VERSION-0.16.4-blue)](CHANGELOG.md) [![Home Assistant](https://img.shields.io/badge/HOME%20ASSISTANT-%3E%3D2026.8.0-41BDF5.svg)](https://www.home-assistant.io) [![Découvre ma vitrine](docs/badges/vitrine-badge-40.svg)](https://xav59213.github.io/) [![GitHub Stars](https://img.shields.io/github/stars/XAV59213/nuki_accesxa?style=social)](https://github.com/XAV59213/nuki_accesxa/stargazers)

[![Discuter sur Forum Domotique](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/)

📖 Guide complet en français sur [la page Nuki Accès XA de ma vitrine](https://xav59213.github.io/mes-integrations/nuki-accesxa/) · [toutes mes intégrations](https://xav59213.github.io/mes-integrations/)

[![Buy Me A Coffee](https://img.buymeacoffee.com/button-api/?text=xav59213&emoji=&slug=xav59213&button_colour=5F7FFF&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)](https://www.buymeacoffee.com/xav59213)

<!-- ha-marketplace:exclude-start -->
## Via HACS (recommandé)

> [!NOTE]
> L'intégration est disponible dans la **liste par défaut de HACS**. Il s'agit d'une intégration communautaire : elle ne fait pas partie des intégrations officielles de Home Assistant (Marketplace / core).

1. Ouvrir **HACS**, rechercher **Nuki Accès XA**.
2. **Télécharger**, puis redémarrer Home Assistant.
3. **Paramètres → Appareils et services → Ajouter une intégration → Nuki Accès XA**.

[![Ouvrir le dépôt dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=XAV59213&repository=nuki_accesxa&category=integration)

[![Configurer l'intégration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=nuki_accesxa)

**Installation manuelle** : copier `custom_components/nuki_accesxa` dans `config/custom_components/` puis redémarrer.
<!-- ha-marketplace:exclude-end -->

# Nuki Accès XA

<img src="docs/images/logo.png" alt="Logo Nuki Accès XA" height="72">

Intégration **Home Assistant** pour gérer les **codes Keypad Nuki** d'une **résidence principale** et de **logements en
location**, avec une **Nuki Smart Lock Pro (5ᵉ génération)** et un **Keypad 2 NFC**, via l'API Nuki Web.

**Version actuelle :** 0.16.4 · Home Assistant **2026.8.0+** · licence MIT

> Projet indépendant, non affilié à Nuki Home Solutions. « Nuki » est une marque de son propriétaire.
> Utilisée sur une Smart Lock Pro réelle. Les tests automatiques du dépôt restent en simulation : voir [État de la vérification](#état-de-la-vérification).

## Matériel compatible

| Nuki Smart Lock Pro (5ᵉ génération) | Nuki Keypad 2 NFC |
|:---:|:---:|
| <img src="docs/images/smart-lock-pro.png" alt="Nuki Smart Lock Pro 5ᵉ génération" width="260"> | <img src="docs/images/keypad-2-nfc.png" alt="Nuki Keypad 2 NFC" width="260"> |
| [Page produit](https://nuki.io/en/products/smart-lock-pro-5th-gen) | [Page produit](https://nuki.io/en/products/keypad-2-nfc) |

*Images © Nuki Home Solutions.* Le Smart Lock Pro intègre le Wi-Fi : aucun Bridge n'est nécessaire pour l'API Nuki Web.
Les autres appareils du compte sont pris en charge : serrures Smart Lock 1/2/3/4/5, Smart Door et **Nuki Opener**
(interphone : Ring to Open, mode continu, sonnerie, codes Keypad). Seuls les **codes du Keypad** sont créés et supprimés.

## Fonctionnalités

| Domaine | Ce que ça fait |
|---|---|
| Deux types de logement | **Maison principale** (famille, soignants, amis, services : présence, dernière ouverture, planning des accès) ou **Location** (séjours + profils), choisi par logement, changeable plus tard sans entité orpheline |
| Codes voyageurs | Un code Keypad à 6 chiffres par séjour, créé quelques jours avant, valide de l'arrivée au départ (avec marges), supprimé après |
| Profils d'accès | Ménage, médecin, infirmière, gardien, amis, famille, personnalisé : jours, plages horaires, dates, calendrier HA (avec **code fixe** entre les événements et **filtre sur le titre**) |
| Famille | Un code **par membre** (entités `person`), attribution **locale uniquement**, notification mobile facultative |
| Suspension | Activer/suspendre/supprimer un profil depuis les options, un service, un interrupteur ou la carte |
| Passages | Qui est passé, quand (profils) ; **arrivée réelle** d'un voyageur à la première ouverture ; historique local |
| Adresse et carte | Adresse + coordonnées par logement (`zone.home` par défaut), liens Google Maps / Waze / Apple Plans, carte Leaflet |
| Serrure | État, porte (détecteur appairé), batterie, Keypad, télécommandes, mode, connexion, firmware, journal d'activité ; entité `lock` **facultative** |
| API Nuki Web | Couverture complète par services : voir [docs/API_COVERAGE.md](docs/API_COVERAGE.md) |
| Toutes les autorisations | Comptes de l'appli, codes Keypad, **empreintes** (comme propriété d'un code Keypad), **télécommandes (Fob)** et badges NFC, utilisateurs du compte Nuki Web, listés **en lecture seule** par défaut (onglet *Autorisations* de la carte) |
| Français / English / Deutsch / Italiano / Nederlands | Interface, cartes et notifications en **cinq langues** (langue de Home Assistant), blueprints bilingues français / anglais et versions en allemand, italien et néerlandais ; README en anglais : [README.en.md](README.en.md) |
| Cartes Lovelace | Cinq cartes avec éditeur visuel : principale (onglet *Autorisations*), calendrier, carte géographique, historique des passages, vue d'ensemble (page Statut) |
| Ménage entre séjours | Le code du profil Ménage est programmé automatiquement **du départ (+ délai) à l'arrivée suivante**, avec heure de fin au plus tard, durée maximale et cas « pas de séjour suivant » |
| Nuki Opener | États (en ligne, Ring to Open, mode continu), **sonnerie** (avec suppression de sonnerie) depuis le journal, actions RTO / mode continu / gâche **derrière une option**, codes Keypad des profils sur l'Opener |
| Temps réel (option) | Récepteur de **webhooks Nuki** signés (Nabu Casa ou URL externe), sondage allongé tant qu'ils arrivent ; exige une intégration **Nuki Advanced API** — voir [Temps réel](#temps-réel-webhooks-nuki) |
| Blueprints | Batterie faible, message d'accueil (et **agent d'entretien** entre deux séjours), rappel de fin d'accès, tentatives Keypad refusées, nouvelle autorisation hors intégration, porte restée ouverte, porte ouverte alors que verrouillée, télécommande utilisée, **sonnerie Opener** |
| Veille de la maison | **Photo à chaque entrée** (caméra au choix, Frigate facultatif, stockage privé), **sécurité de nuit**, **bilan de la semaine**, **batterie anticipée** (maison principale) — voir [Surveillance de la maison principale](#surveillance-de-la-maison-principale) |
| Assist | Un capteur « Résumé (Assist) » avec une phrase prête à lire par la voix |
| Sécurité | Jeton jamais journalisé, aucun nom de personne chez Nuki, diagnostics masqués, PIN lisible par un administrateur seulement |

## Prérequis

- Un compte **Nuki Web** et un **jeton d'API** (web.nuki.io → API → Jetons d'API). Portées : `smartlock`, `smartlock.auth`,
  `smartlock.log`. **`smartlock.action`** seulement si vous activez l'entité `lock` ou le service `lock_action`.
- Un Smart Lock Pro 5 (ou une serrure compatible) avec un **Keypad 2 NFC** appairé.
- Pour une location : un **calendrier Home Assistant** (Airbnb, Booking, Google Agenda, CalDAV…) ou une URL iCal.

## Configuration

1. Collez le jeton. L'intégration liste vos serrures.
2. **Type de logement** : *Maison principale* ou *Location*. Donnez un nom, choisissez la ou les serrures,
   puis (location) le calendrier source. L'adresse et l'emplacement sont facultatifs.
3. Ajoutez d'autres logements ou des profils d'accès, puis terminez.

Le type est défini **par logement**. Pour des types différents selon la serrure (par exemple la porte de la maison en
résidence principale et celle du gîte en location), créez **un logement par serrure**.

### Plusieurs logements sur une même serrure

C'est **possible** : chaque logement garde ses propres séjours, profils et codes (noms `NA-…` distincts), et la limite de
190 codes s'apprécie sur l'ensemble de la serrure. Deux règles simples :

- ne déclarez **jamais le même calendrier** dans deux logements d'une même serrure (le séjour recevrait deux codes) ;
- pour une maison occupée toute l'année, un seul logement suffit : n'ajoutez pas de logement « de test » sur la même porte.

Quand vous choisissez une serrure déjà utilisée par un autre logement, le formulaire vous **avertit une fois** ; validez à
nouveau pour confirmer. Les entités d'un logement ou d'une serrure retirés de la configuration sont **supprimées
automatiquement du registre** au rechargement (plus d'entités « indisponibles » orphelines).

### Calendrier injoignable : réparation guidée

Si la source de réservations d'un logement ne répond plus, aucun code n'est touché et une **réparation** apparaît
(*Paramètres → Système → Réparations*). Le bouton **Corriger** ouvre un assistant qui permet de choisir un autre
calendrier Home Assistant ou une autre URL iCal pour ce logement ; l'intégration se recharge ensuite d'elle-même.

### Rattacher un calendrier ou une URL iCal (import guidé)

*Options → Rattacher un calendrier / une URL iCal* : choisissez un logement en location, puis le calendrier Home Assistant
et/ou l'URL iCal à ajouter. La source est **lue une fois, en lecture seule**, avant toute modification ; l'assistant affiche
alors un **aperçu** (nombre de séjours, dates et nombre de nuits des prochains) et vous laisse *Rattacher cette source* ou la
modifier. Une source illisible ou déjà rattachée est refusée avec un message clair. L'aperçu ne montre **jamais** de nom de
voyageur ni de titre d'événement, et rien n'est écrit chez Nuki pendant l'assistant.

### Langues

**Langues prises en charge : français, English, Deutsch, Italiano, Nederlands.** L'assistant de configuration, les entités, les états, les
réparations, les actions, les cartes Lovelace et les notifications existent dans ces cinq langues ; les blueprints existent en version bilingue français / anglais et, dans des fichiers
séparés, en allemand, italien et néerlandais. La langue suit celle de Home Assistant (les autres langues
retombent sur l'anglais) ; les dates des cartes suivent votre région et le format 12 h / 24 h de votre profil. Les
notifications envoyées par l'intégration utilisent la langue de Home Assistant ; chaque blueprint propose une entrée
*Langue du message* (français par défaut). Ce guide existe aussi en [anglais](README.en.md), en [allemand](README.de.md), en [italien](README.it.md) et en [néerlandais](README.nl.md).

### Choisir la source des réservations

Home Assistant sait lire les agendas ; l'intégration prend donc le calendrier de votre choix :

- Airbnb, Booking, VRBO… exportent un lien **iCal** : ajoutez-le dans Home Assistant avec l'intégration **Calendrier distant
  (Remote Calendar)**, puis choisissez l'entité `calendar.*` créée.
- Google Agenda, CalDAV, Microsoft 365… : choisissez directement l'entité `calendar.*`.
- Sinon, collez une URL iCal dans l'intégration.

Les événements nommés « Not available », « Blocked », « Indisponible », « Bloqué » sont ignorés (jours bloqués, pas des séjours).

## Scénario 1 — Maison principale

Vous habitez le logement, aucune réservation : seuls les **profils** servent.

1. Ajoutez le logement en *Maison principale* (l'emplacement est `zone.home`).
2. Créez des profils (options → *Ajouter un profil d'accès*) :
   - **Ménage** : mardi et vendredi, 09:00–12:00 ;
   - **Infirmière** : tous les jours, 07:00–08:00 ;
   - **Famille** : sélectionnez les `person` concernées, chacune reçoit son propre code.
3. Le code n'est actif que dans la plage. Un passage est notifié et inscrit à l'historique.
4. En vacances ? Un interrupteur *suspend* le profil sans perdre son code ; il se réactive d'un clic.

## Scénario 2 — Location

1. Ajoutez le logement en *Location* avec son calendrier, les heures d'arrivée/départ par défaut (16:00 / 10:00),
   les marges (30 min avant/après) et le nombre de jours avant l'arrivée pour créer le code (2).
   Entre deux séjours consécutifs, les marges sont bornées : si elles se chevauchent, l'intervalle entre le départ et l'arrivée
   est partagé en son milieu, pour que l'ancien et le nouveau code ne soient jamais valables en même temps.
2. Renseignez l'**adresse** et les **coordonnées** du logement pour le message d'accueil.
3. Chaque séjour génère un code ; à l'arrivée l'événement `nuki_accesxa_arrival` part, à la première ouverture avec le code
   `nuki_accesxa_guest_arrived` (arrivée réelle), au départ `nuki_accesxa_departure`, et le code est supprimé.
4. Ajoutez un profil **Ménage** *piloté par un calendrier* : il n'est actif que pendant les événements de ce calendrier
   (par exemple le créneau de ménage entre deux séjours).

## Maison principale : famille, soignants, amis et services

Une **maison principale** n'a ni séjour, ni voyageur, ni réservation. L'intégration montre à la place **qui est à la maison**, **qui est
passé** et **ce qui est prévu aujourd'hui**, pour les profils rattachés à cette maison : **Famille**, **Soignants** (médecin,
infirmier·ère), **Amis**, **Services** (ménage, gardien) et **Autres** (personnalisé). Les deux types sont bien distincts :

| | 🏠 Maison principale | 🧳 Location |
|---|---|---|
| Badge de la carte, modèle de l'appareil | maison avec cœur, vert, « Maison principale » | valise, orange, « Location » |
| Entités du logement | Présence famille, Quelqu'un à la maison, Dernière ouverture par / à, une présence par membre, Planning des accès | Occupation, Prochaine arrivée, Arrivée réelle, Séjour en cours, État du séjour, Occupé, Réservations |
| Carte principale | groupes (Famille, Soignants, Amis, Services), visites prévues aujourd'hui, accès existants à rattacher | séjour en cours ou prochain, code du séjour |
| Calendrier | **Planning des accès** (mois et semaine) | **Séjours** en bandes |
| Notifications facultatives | arrivée / départ d'un membre, passage hors créneau, visite manquée | arrivées, départs, ménage |
| Blueprints | étiquette *Maison principale* | étiquette *Location* ; *Tous types* pour les autres |

![Maison principale — données fictives](docs/images/maison-principale-light.png)

**Qui compte comme « à la maison ».** Un membre de la famille lié à une entité `person` est à la maison quand cette entité est
`home`. Pour les autres (infirmière, ménage, amis…), Nuki ne signale pas la sortie : « sur place » est une **estimation** déduite
du dernier passage au Keypad ou à l'empreinte, bornée par la fin du créneau. Aucun code et aucun nom Nuki n'apparaissent.

**Ce que la carte suit.** Elle est pilotée par les profils **rattachés à la maison choisie** : profils créés ici et accès existants
**adoptés** (voir *Accès existants importés*), pas ceux d'une autre maison qui partage la serrure. Un groupe vide est masqué ; ajouter,
retirer ou rattacher un profil met la carte à jour sans recharger. Chaque profil montre sa présence, son dernier passage, ses
créneaux du jour, les visites de la semaine, l'œil du code (administrateur, option activée) et les actions rapides : suspendre /
reprendre le code, prolonger un accès de 1 ou 7 jours (`extend_profile_access`). Les accès existants non rattachés restent dans une
liste repliée « à rattacher ».

### Changer le type d'un logement

*Paramètres → Appareils et services → Nuki Accès XA → Configurer → **Changer le type d'un logement (location ↔ maison principale)***,
choisir le logement, puis **Maison principale** (ou **Location**) et confirmer. À la création d'un logement, le type est demandé
**en premier**, avec une explication de chaque choix.

Le **type actuel est présélectionné** : valider sans changer n'a aucun effet (un message l'indique). Dans la liste des appareils,
« Maison principale » / « Location » n'apparaît que sur les **logements** ; le compte s'appelle « Compte Nuki Web » et la serrure affiche son vrai
modèle (par ex. « Smart Lock Pro (5e gén.) »).

- Les entités propres à l'ancien type sont **supprimées du registre** (aucune entité orpheline) ; celles du nouveau sont créées.
- Location → maison principale : les réservations ne sont plus lues ; les codes voyageurs gérés par l'intégration sont supprimés au
  cycle suivant (la confirmation le rappelle). Les calendriers et les heures sont conservés si vous revenez à *Location*.
- Maison principale → location : les profils restent ; renseignez ensuite un calendrier ou une URL iCal.

Le champ **Membres de la famille sans code Keypad** (entités `person`) alimente la présence ; **Alertes de la maison** active, si vous le voulez,
l'arrivée / le départ d'un membre, le passage hors créneau et la visite manquée (tout est **désactivé par défaut**). Chaque profil
garde sa propre option de notification de passage.

### Planning des accès

La carte calendrier affiche, pour une maison principale, le **Planning des accès** à la place des séjours : créneaux récurrents des
profils rattachés (colorés par groupe), **passages réels** tirés du journal, visites **manquées** (✗) et passages **hors créneau** (⚠).
Vues **mois** et **semaine** ; réglage `mode: auto` (par défaut), `stays` ou `plan`. L'entité `calendar` *Planning des accès* expose les
mêmes créneaux à Home Assistant. Nuki applique les créneaux côté serveur : un passage hors créneau est donc rare (accès adopté mal
configuré, par exemple).

![Planning des accès — données fictives](docs/images/planning-acces-light.png)

## Fonctions de la maison principale

Quatre fonctions complémentaires, réservées aux **maisons principales** (Options → *Fonctions de la maison principale* : choisissez la
maison, puis la fonction). Elles s'appuient sur l'API Nuki Web et sur la présence des entités `person` ; aucun code et aucun nom
n'apparaissent dans les états, les attributs, les journaux, les événements, les notifications ou les diagnostics.

![Maison principale : enfants, verrouillage automatique, code temporaire, vacances — données fictives](docs/images/maison-fonctions-light.png)

### Retour des enfants

Désignez les **enfants** (entités `person`, déjà membres de la famille) et l'**heure de retour attendue par jour de semaine**
(ex. lundi, mardi, jeudi, vendredi 17:30, mercredi 12:30) avec une **tolérance**. Un retour est reconnu par le **code Keypad**, l'**empreinte**,
la **télécommande** ou l'**appli** de l'enfant (accès rattaché à la personne), à défaut par l'**arrivée de sa présence** à la maison ; un passage du matin
n'est pas un retour. À chaque retour : événement `nuki_accesxa_child_home` et notification. Passé l'heure prévue plus la tolérance sans retour :
événement `nuki_accesxa_child_late` et alerte (une seule par jour, jamais à retardement après un redémarrage). Vous pouvez désigner une entité qui
**ignore** le jour (vacances scolaires, jour off, calendrier) ou une entité « jour travaillé » ; les services de notification sont réglables (boutons
**Marquer rentré** et **OK** sur l'appli mobile). Entités : `binary_sensor` *rentré(e) aujourd'hui* et `sensor` *dernier retour*, par enfant.
Service `mark_child_home` pour déclarer un retour à la main.

### Verrouillage quand tout le monde est parti

Quand la présence de la famille tombe à **zéro** pendant le délai choisi (5 min par défaut) et que la serrure est **déverrouillée**, elle est
**verrouillée** (action Nuki « lock », jamais « unlock ») et vous êtes prévenu. Si le détecteur indique la **porte ouverte**, rien n'est verrouillé :
une alerte « porte restée ouverte » part à la place (avec un bouton **Verrouiller maintenant**). Option : ne pas verrouiller quand une **personne de passage**
(infirmière, ménage…) est **estimée** à l'intérieur. Un **interrupteur par maison** (*Verrouillage auto quand tout le monde est parti*, éteint par défaut) active la fonction ; la
présence inconnue n'a jamais pour effet de verrouiller. L'intégration **ne déverrouille jamais** automatiquement ; un Opener n'est pas concerné.

### Code temporaire en un clic

Le service `create_temporary_code` (ou le bouton de la carte) crée un code **`NA-TMP-…`** pour une durée **30 min, 1 h, 2 h, 4 h ou 1 jour**, avec un
**libellé** local (Livreur, Artisan, Visite…) qui n'est jamais envoyé à Nuki. Le **code n'est renvoyé qu'à un utilisateur administrateur** (réponse du service, si l'option
d'affichage des codes est activée) : la carte l'affiche **une seule fois** dans une boîte de dialogue, avec **Copier** et **Partager**, puis l'efface (2 min au plus). Le code est
**supprimé automatiquement** à l'échéance (+ 2 min), l'option **usage unique** limite la fenêtre à 2 h et supprime le code au **premier passage constaté** (voir les limites
ci-dessous), et une notification prévient au premier usage. Le blueprint *Sonnerie* peut proposer le bouton **Créer un code 2 h** (notification actionnable) : le code
n'est jamais dans la notification, il se lit dans la carte. Le plafond souple de **190 codes Keypad** par serrure est respecté. Entité : `sensor` *Codes temporaires* (nombre).

**Jamais « Actif » sans code réel chez Nuki (0.13.0).** Un code n'est affiché *Actif* que si son autorisation existe vraiment sur la serrure : la création est
**annulée avec une erreur claire** si aucune serrure n'est configurée ou si l'autorisation n'apparaît pas dans le délai (avertissement dans le journal, sans le code) ; l'état
est recoupé à chaque cycle avec les autorisations de Nuki (*En attente* pendant la synchronisation, *Erreur : non créé sur Nuki* sinon). Un code fantôme déclenche une
**réparation**, une notification (sans code) et l'événement `missing` ; la carte propose **Réessayer** (action `retry_temporary_code`) ou **Supprimer**.

![Code temporaire en erreur : non créé sur Nuki — données fictives](docs/images/code-temporaire-erreur-light.png)

![Code temporaire affiché une seule fois — code fictif](docs/images/code-temporaire-light.png)

### Mode vacances

Un **interrupteur par maison** (*Mode vacances*) ou le service `set_vacation_mode` **suspend** (désactive, sans supprimer) les codes des profils non familiaux et les codes
Keypad **adoptés**, sauf une **liste à garder** (gardien, voisin) ; la famille peut être incluse en option. Début et fin (dates) facultatifs : sans date, le contrôle est
manuel. La carte demande une **confirmation** avec un aperçu (`dry_run`), affiche un **badge** (carte et vue d'ensemble), et à la fin **rétablit exactement l'état précédent**
(ce qui était déjà suspendu le reste). L'état est **conservé au redémarrage**. Les accès Nuki non adoptés ne sont **jamais touchés** ; les accès adoptés ne sont modifiés que si
l'option *Autoriser … les autorisations existantes* est activée, et suivent le **garde-fou de 5 modifications par heure** : un grand nombre d'accès est traité **par lots** sur
plusieurs heures (la carte indique le délai estimé), sans jamais dépasser la limite en silence.

![Confirmation du mode vacances avec aperçu — données fictives](docs/images/mode-vacances-light.png)

**Limites à connaître.** Nuki n'a **pas de code à usage unique** : « usage unique » = fenêtre courte + suppression au premier passage lu dans le journal (au rythme du sondage,
presque en temps réel avec les webhooks). La présence d'une personne de passage est une **estimation**. Les horaires de retour sont **communs** aux enfants d'une maison.

## Surveillance de la maison principale

Quatre fonctions de veille, réservées aux **maisons principales** (Options → *Fonctions de la maison principale* : *Photo à chaque entrée*, *Sécurité de nuit*,
*Bilan de la semaine*, *Batterie anticipée*). Tout est **désactivé par défaut** (sauf l'estimation de batterie, passive). Aucun code, aucun nom de voyageur ni nom Nuki
n'apparaît dans les états, attributs, journaux, événements, notifications ou diagnostics : seuls les **libellés de profils** (Famille, Infirmière…) sont utilisés.

![Photos, sécurité de nuit, bilan de la semaine et batterie anticipée — données fictives](docs/images/veille-photos-nuit-bilan-light.png)

### Photo à chaque entrée

Choisissez par maison **une caméra** (n'importe quelle entité `camera` de Home Assistant : Frigate, Reolink, ONVIF… ; Frigate n'est pas obligatoire) et un **délai** (2 s par défaut,
pour laisser la personne entrer dans le champ). À chaque **entrée identifiée** (code ou empreinte d'un profil, membre de la famille, code temporaire, accès adopté ou télécommande liée),
l'intégration prend un instantané, le range dans un **dossier privé** et :

- joint la photo à la **notification** (application mobile : `data.image` + pièce jointe) ; une seule notification par entrée (la photo et l'alerte de nuit sont fusionnées) ;
- affiche une **vignette** dans la carte *Historique* et dans l'activité de la carte principale (administrateurs seulement) ;
- si l'intégration **Frigate** est présente et l'option *Source : Frigate* choisie, utilise l'instantané récent de l'entité `image` Frigate de la caméra (priorité à `person`),
  **sinon** retombe sur `camera.snapshot`. Le **clip vidéo Frigate n'est pas repris** (instantané seulement).

Réglages : activation (**désactivée par défaut**), caméra, délai, **conservation** (1, 3, 7, 14, 30, 60 ou 90 jours ; 7 par défaut), source, stockage, photographier aussi la famille, notification avec photo.
Les entrées d'un accès **inconnu** (ni profil, ni code temporaire, ni accès adopté) ne sont photographiées que **de nuit**. Les séjours de voyageurs ne sont pas enregistrés.

**Confidentialité des photos.**

- Stockage **privé** : `<config>/nuki_accesxa_photos/` (jamais `/config/www`, donc jamais servi sans authentification) ou, au choix, `<média>/nuki_accesxa_photos/` — dans ce cas les
  fichiers sont **visibles dans le navigateur de médias** de Home Assistant par ses utilisateurs.
- Fichiers nommés par un **identifiant aléatoire** de 80 bits ; l'adresse `/api/nuki_accesxa/photo/<id>` **exige une authentification** Home Assistant, ou un **lien signé**
  de courte durée (24 h dans les notifications, 60 min dans les cartes, réservé aux administrateurs). Aucune photo n'est accessible par une adresse publique sans jeton.
- **Nettoyage automatique** selon la durée de conservation (balayage toutes les 30 min : photos expirées et fichiers orphelins) ; service `delete_entry_photos` pour tout effacer ;
  les photos sont **supprimées** quand l'intégration est retirée. Les diagnostics n'indiquent que des **comptages**.
- Pensez à l'information des personnes concernées (affichage, RGPD) : c'est à vous de la fournir.

### Sécurité de nuit

Un **interrupteur par maison** (*Mode nuit*, **désactivé par défaut**) et une **plage de nuit** (23:00 → 06:00 par défaut, passant minuit). Au **début de la nuit**, une seule fois par nuit :

- serrure **déverrouillée** et porte **fermée** (ou sans détecteur de porte) → l'intégration **verrouille** (seule l'action *lock* est envoyée) ; échec → alerte ;
- porte **ouverte** → alerte « porte ouverte » (la serrure n'est pas touchée) ;
- **jamais de déverrouillage automatique**.

Pendant la nuit : alerte pour **toute entrée** (qui, quand, photo si activée) ; la **famille** est facultative (option) et peut être **réduite au silence personne par personne**. Une alerte **critique**
(iOS : niveau d'interruption *critical* ; Android : canal `alarm_stream`) est envoyée si la porte reste ouverte plus de **N minutes** (10 par défaut), **une fois par ouverture** — il faut pour cela un **détecteur de porte** Nuki.
Événement `nuki_accesxa_night` (`entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`) et blueprint 🏠 *Sécurité de nuit* (lumière, sirène, caméra, message…).

### Bilan de la semaine

Jour et heure réglables (**dimanche 19:00** par défaut, **désactivé par défaut**) ; rattrapage le jour même si Home Assistant était arrêté. Le bilan couvre les 7 derniers jours : entrées par **groupe**
(famille, soignants, amis, inconnu…) et par profil, **visites de soin** faites / prévues / manquées (un créneau n'est compté qu'une fois terminé, +30 min de grâce), entrées **hors créneau**, entrées **de nuit**, codes temporaires **créés**
et **utilisés**, état de la **batterie**. Il est envoyé par notification (et, au choix, en **notification persistante**), publié par l'événement `nuki_accesxa_weekly_report`, résumé par les capteurs *Bilan de la semaine* (date d'envoi, attribut `report`)
et *Entrées (7 jours)*, et affiché dans la carte principale (aperçu + bouton *Envoyer maintenant*). Service `send_weekly_report` (administrateur ; `property_id` facultatif) qui renvoie le bilan. **Libellés de profils et compteurs seulement.**

### Batterie anticipée

L'intégration conserve l'historique du **pourcentage de batterie de la serrure** (jusqu'à 120 jours ; pas de relevé pendant une charge) et estime par **régression linéaire** (fenêtre réglable de 30 à 90 jours, 60 par défaut)
quand elle atteindra le **seuil de remplacement (15 %)**. Capteurs (diagnostic) *Batterie : jours restants (estimé)* et *Batterie : remplacement estimé* (date). Un **changement de pile** (remontée d'au moins 10 points) **remet la tendance à zéro** ;
avec **moins de 5 relevés ou moins de 3 jours** de recul, ou sans baisse mesurable, l'état est **inconnu** (attribut `reason`). **Rappel** N jours avant (7 par défaut, au plus tous les 3 jours, événement `nuki_accesxa_battery_forecast`) et **réparation**
Home Assistant quand la batterie est critique. Les réglages viennent de la première maison principale de la serrure.

**Limite Keypad.** L'API Nuki ne donne **pas le pourcentage du Keypad**, seulement l'indicateur *critique* : il n'y a donc **pas d'estimation pour le Keypad**, seulement l'alerte (notification, réparation, pastille) quand il devient critique.

## Profils d'accès

| Type | Préfixe Nuki | Usage typique |
|---|---|---|
| Ménage | `NA-MEN-` | créneaux hebdomadaires |
| Médecin | `NA-MED-` | passages ponctuels |
| Infirmière | `NA-INF-` | tous les jours, plage courte |
| Gardien | `NA-GAR-` | accès étendu, surveillance |
| Amis | `NA-AMI-` | période donnée |
| Famille | `NA-FAM-` | un code par personne |
| Personnalisé | `NA-PER-` | tout le reste |
| *(voyageur)* | `NA-VOY-` | séjour d'une location |

Le nom envoyé chez Nuki est `NA-<TYPE>-<8 caractères hexadécimaux>` : **aucun libellé, nom ou adresse ne quitte Home Assistant**.

- **Planification** : jours de la semaine, plage horaire, dates de début/fin facultatives, ou événements d'un calendrier HA
  (voir [Profil piloté par un calendrier](#profil-piloté-par-un-calendrier--code-fixe-pour-des-voisins-un-gardien-danimaux-des-visiteurs)).
- **Suspension** : le code est désactivé chez Nuki mais conservé ; un profil suspendu sans code n'est pas créé.
- **Suppression** : le code est supprimé chez Nuki. Une date retirée provoque une reconstruction (suppression puis recréation,
  même code) car l'API ne sait pas effacer une date.
- **Historique** : chaque passage réussi est inscrit localement (200 derniers) et déclenche `nuki_accesxa_profile_access`.
- **Limite** : 190 codes Keypad au plus (le matériel en accepte 200) ; au-delà, les créations sont différées et une réparation
  est signalée.
- **Appareils** : par logement, choisissez les serrures / Opener qui reçoivent les codes de profils (*Options → Ménage entre
  séjours & appareils*). Par défaut, tous les appareils du logement ; les codes de profils sont retirés des appareils décochés.

### Profil piloté par un calendrier : code fixe pour des voisins, un gardien d'animaux, des visiteurs

*Options → Ajouter un profil d'accès* (ou *Modifier / suspendre un profil*), champ **Planifier depuis un calendrier** : le profil suit un calendrier
Home Assistant (calendrier local, Google Agenda, CalDAV, iCal distant…). Le code est créé quelques jours avant l'événement en cours ou le prochain
(réglage « Créer le code N jours avant », 2 par défaut), vaut du début à la fin de l'événement (un événement « journée entière » couvre les journées
complètes), puis, **par défaut, il est supprimé** : chaque événement reçoit un **nouveau code**. Deux options (elles demandent un calendrier) :

| Option | Effet |
|---|---|
| **Garder le même code entre les événements** (`keep_code`) | Sans événement, le code est **désactivé chez Nuki, jamais supprimé**, et conservé dans Home Assistant. À l'événement suivant (dans la fenêtre de création), il est **réactivé avec le même code** et les dates de cet événement. Idéal pour des voisins ou des visiteurs réguliers. |
| **Filtre sur le titre de l'événement** (`title_filter`) | Seuls les événements dont le **titre contient** ce mot ou ce texte (majuscules / minuscules ignorées) comptent pour ce profil. Un seul calendrier partagé peut ainsi servir plusieurs profils. Vide = tous les événements. Le titre reste dans Home Assistant : il n'est jamais envoyé à Nuki. |

- **État affiché** (carte, capteur *Accès …*) pour un code fixe : **En attente du prochain événement** (aucun code chez Nuki, ou événement proche pas encore commencé),
  **Actif** pendant l'événement, **Suspendu entre les événements** (le code existe mais il est désactivé). Le capteur expose aussi `keep_code`, `title_filter` et la fenêtre.
- **Autorisation supprimée hors de l'intégration** (depuis l'appli Nuki) : elle est recréée **avec le même code** au prochain événement (jamais entre deux événements).
  Si ce code est entre-temps pris par une autre autorisation, ou refusé par Nuki, un **nouveau code** est généré et un avertissement est écrit dans le journal (sans le code).
- **Mode vacances** : le profil est suspendu comme les autres (sauf s'il est dans la liste « à garder actif »). À la fin des vacances, **le calendrier décide** :
  un code fixe n'est jamais réactivé en dehors de ses événements.
- **Calendrier injoignable** : un code fixe n'est ni désactivé ni supprimé « au cas où » ; la dernière fenêtre connue est conservée jusqu'à son terme.
- **Limites** : un code gardé compte dans les 200 codes du Keypad (seuil logiciel 190). Le calendrier est lu sur 60 jours ; un seul événement (en cours ou prochain) à la fois par profil.
  Pour **changer** un code fixe (fuite, départ d'un voisin), supprimez le profil puis recréez-le : il reçoit un nouveau code.

![Profils pilotés par un calendrier — données fictives](docs/images/code-fixe-calendrier-light.png)
*Carte principale (données fictives) : un profil à code fixe « suspendu entre les événements », un gardien d'animaux actif, des visiteurs planifiés, un code fixe en attente de son premier événement.*

## Accès existants importés comme profils

Vos codes, empreintes, comptes de l'appli, télécommandes et badges NFC **déjà créés chez Nuki** (application ou Nuki Web)
apparaissent comme des profils « importés », sans rien reconfigurer :

- **Carte principale** : section *Accès existants (importés de Nuki)* sous les intervenants, avec le nom (administrateurs ;
  option *Afficher les noms des autorisations*, activée par défaut), le type, les **empreintes** d'un code Keypad (nombre et
  noms), le planning, l'état (actif, désactivé, planifié, expiré) et le dernier passage.
- **Capteurs** : un capteur *Accès existant \<libellé\>* par code Keypad, compte de l'appli ou badge NFC (les télécommandes
  gardent leur capteur *Télécommande*) ; état = état de l'accès, attributs = type, empreintes, planning, dernier passage,
  nombre de passages suivis, type de profil et personne adoptés. **Jamais le code.**
- **Historique** : chaque usage est rattaché à l'accès (ligne du journal Nuki portant son `authId`, ou avancement de
  `lastActiveDate`) et visible dans la carte *Historique* par les administrateurs.
- **Adopter** (administrateurs) : bouton *Adopter* d'un accès, ou service `adopt_authorization` ; on lui associe un **type de
  profil** (famille, ménage, amis…) et/ou une **personne** Home Assistant. L'adoption n'est stockée que dans Home Assistant :
  rien n'est renommé, recréé ni envoyé à Nuki. *Libérer* retire l'adoption.
- **Sécurité** : un accès importé n'est **jamais supprimé par la rotation** (seuls les codes préfixés `NA-` le sont, et tout
  accès adopté est exclu de chaque plan de suppression). Activer, désactiver ou supprimer un accès existant reste soumis à
  l'option *Autoriser … les autorisations existantes* (éteinte par défaut) et à une confirmation.
- **Option** : *Afficher les accès Nuki existants comme profils* (activée par défaut ; carte : `show_imported: false` pour
  masquer la section).

![Accès existants importés — données fictives](docs/images/profils-importes-light.png)
*Section « Accès existants » (données fictives) : codes avec empreintes, badge, télécommande, comptes de l'appli, adoption.*

![Adopter un accès existant — données fictives](docs/images/profils-importes-adopter.png)

## Ménage entre séjours

Pour une **résidence en location**, *Options → Ménage entre séjours & appareils* relie un profil (en général *Ménage*,
`NA-MEN-…`) aux réservations :

| Réglage | Effet |
|---|---|
| Activer | le profil ne suit plus ses horaires hebdomadaires : son code est valable **entre deux séjours** |
| Délai après le départ | début du créneau = heure de départ + délai (0 par défaut) |
| Heure de fin au plus tard | coupe le créneau (le jour même, ou le lendemain si l'heure est déjà passée) |
| Durée maximale | 12 h par défaut |
| Pas de séjour suivant | ne rien faire (par défaut) ou ouvrir un créneau de durée fixe (4 h par défaut) |

Mêmes garde-fous que les autres profils : code à 6 chiffres conservé, création quelques jours avant, limite de 190 codes,
suppression après le créneau. Les créneaux apparaissent **en vert** dans la carte calendrier (🧹), les passages dans la
carte historique (« Ménage entre séjours »). L'événement `nuki_accesxa_code_created` porte `turnover: true` : le blueprint
**Message d'accueil**, réglé sur *Ménage entre séjours*, prévient l'agent d'entretien (code, adresse, créneau).

## Porte restée ouverte

Pour **chaque logement** (location *et* maison principale), *Options → Porte restée ouverte* règle la surveillance de la porte. Elle réutilise l'état
de porte déjà lu sur la serrure (détecteur *Nuki Door Sensor* ou détecteur intégré du Smart Lock Pro) : aucun appel Nuki de plus.

| Réglage | Effet |
|---|---|
| Délai avant l'alerte | par défaut le réglage général *Porte ouverte* ; le capteur **Porte restée ouverte** s'allume après ce délai |
| Rappels (intervalle, maximum) | un rappel toutes les N minutes, jusqu'au maximum choisi ; 0 = aucun rappel |
| Report | durée de **Reporter** (30 min par défaut) |
| Alerte renforcée | délai plus court (jamais plus long que le délai normal), rappels deux fois plus fréquents, notification **critique** |
| Notifications | via les cibles de notification du logement (ou le service général) ; le texte ne contient ni code ni nom |

L'alerte est **renforcée** quand le **mode nuit** est actif, quand **tout le monde est parti** (maison principale), en **mode vacances**, ou quand une **location est
vide** (aucun séjour ni ménage en cours). **Acquitter** (« Pris en compte ») arrête les rappels jusqu'à la fermeture de la porte ; **Reporter** les suspend.
L'intégration **ne verrouille jamais** la porte toute seule. Entités : `binary_sensor` *Porte restée ouverte*, `sensor` *Dernière ouverture de la porte*, `button` *Acquitter*
et *Reporter* ; événement `nuki_accesxa_door_left_open` (`type` : `alert`, `escalation`, `reminder`) ; action `acknowledge_door_open`. La section **Porte** de la carte
principale et de la carte d'ensemble affiche l'état, la durée, les raisons et les boutons. Blueprint : *Porte restée ouverte*.

![Porte restée ouverte — alerte renforcée (données fictives)](docs/images/porte-ouverte-light.png)

## Code ménage automatique

Pour une **location**, *Options → Code ménage par séjour* (désactivé par défaut) crée, **après chaque départ**, un code Keypad **`NA-MSJ-…`** pour la personne
qui fait le ménage. Il est valable du **départ + décalage** (30 min par défaut) à la **prochaine arrivée − marge** (60 min par défaut), sans dépasser la durée maximale
(12 h par défaut, 1 à 48 h) ; sans séjour suivant, il dure la **durée par défaut** (4 h), puis il est **supprimé**.

- Garde-fous : limite souple de **190 codes** par serrure, **5 écritures Nuki par heure** au plus (le reste attend le cycle suivant), jamais de suppression en masse,
  les codes ménage d'un autre logement qui partage la serrure ne sont jamais touchés. Exclusif avec le profil *Ménage entre séjours* (un seul des deux par logement).
- Synchronisation en **arrière-plan** (comme les autres codes) : le démarrage n'attend jamais cette étape.
- Visible dans le **Planning des accès**, le calendrier et la carte d'ensemble (créneau, état *actif / à venir / ignoré*). Entités : `binary_sensor` *Code ménage actif*,
  `sensor` *Prochain ménage*. Actions : `skip_cleaner_code` (ignorer ou rétablir un créneau), `regenerate_cleaner_code` (nouveau code). Événement
  `nuki_accesxa_cleaner_code` (`created`, `deleted`, `skipped`, `restored`, `regenerated`), **sans le code**. Blueprint : *Code ménage*.

![Code ménage dans le calendrier — données fictives](docs/images/menage-code-light.png)

## Message d'accueil prêt

Pour une **location**, *Options → Message d'accueil* définit un **modèle** (français par défaut) avec les marqueurs `{prenom}`, `{logement}`, `{arrivee_date}`,
`{arrivee_heure}`, `{depart_date}`, `{depart_heure}`, `{nuits}`, `{adresse}`, `{instructions}`, `{wifi}` et `{code}` (alias anglais acceptés). Le remplacement est
**sûr** (aucun Jinja). Le bouton **Préparer le message d'accueil** et l'action `render_welcome_message` produisent le texte pour un séjour (le prochain par défaut) :
réponse de service pour une automatisation, notification persistante pour l'administrateur.

- Le **code** n'est inclus que si un **administrateur** le demande explicitement (`include_code`) **et** que l'option d'affichage des codes est active.
  La notification persistante, visible de tous les utilisateurs de Home Assistant, ne contient **jamais** le code (`[code non inclus]`).
- Le message rendu n'est **ni stocké, ni journalisé, ni mis en attribut** ; le Wi-Fi et les instructions sont masqués dans les diagnostics.
- **Rien n'est envoyé au voyageur** automatiquement : c'est vous qui copiez ou transmettez le message.

![Message d'accueil prêt — données fictives](docs/images/message-accueil-light.png)

## Nuki Opener

Un Opener (type 2) apparaît comme les serrures, libellé « (Opener) » dans la configuration.

- `binary_sensor` **Ring to Open** et **Mode continu** ; état détaillé (`online`, `ring_to_open_active`, `open`…). L'Opener est
  alimenté par l'interphone : **pas de batterie** (capteur vide).
- Journal : **sonnerie** (action 224) avec la *suppression de sonnerie* (`openerLog.flagDoorbellSuppression`) et la source ;
  événement `nuki_accesxa_ring` (après le premier cycle), historique local, blueprint *Sonnerie*.
- Actions **désactivées par défaut** (option *Autoriser les actions Opener*) : interrupteurs Ring to Open et Mode continu,
  bouton *Ouvrir (gâche électrique)*, service `opener_action`, boutons dans la carte (administrateurs). L'entité `lock` et le
  service `lock_action` refusent un Opener (les codes d'action n'ont pas le même sens).
- Codes Keypad (type 13) : un Keypad appairé à l'Opener reçoit les codes des profils comme une serrure ; une ouverture au
  Keypad par un voyageur compte comme **arrivée réelle**.

## Temps réel (webhooks Nuki)

**Ce qui est possible.** Nuki propose des *webhooks décentralisés* (`/api/decentralWebhook`) : à chaque changement d'état,
nouvelle entrée de journal, autorisation ou configuration, Nuki envoie un POST signé (`X-Nuki-Signature-SHA256`,
HMAC-SHA256 du corps avec le secret reçu à l'enregistrement).

**Ce qui ne l'est pas avec un simple jeton.** L'enregistrement exige le scope OAuth `webhook.decentral`, réservé aux
intégrations **Nuki Advanced API** validées par Nuki (flux OAuth2 *code*). Un jeton d'API créé dans Nuki Web ne l'a pas :
Nuki répond **401**. Dans ce cas l'intégration affiche *Non autorisés (Advanced API requise)*, ouvre une réparation et
**continue par sondage** — rien d'autre ne change.

Quand l'option est activée (*Options → Réglages généraux*, éteinte par défaut) :

1. un webhook Home Assistant est créé (identifiant aléatoire, POST uniquement) ;
2. son adresse publique est un **cloudhook Nabu Casa** si un abonnement est actif, sinon l'URL **externe HTTPS** de Home Assistant ;
3. l'intégration tente l'enregistrement chez Nuki (`DEVICE_STATUS`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`) ;
4. chaque message est **vérifié** avant tout traitement (sinon 401) : un `DEVICE_STATUS` met à jour l'état sans appel API,
   les autres déclenchent une relecture ciblée ;
5. tant que des messages arrivent (ou moins de 26 h après l'enregistrement), le sondage de fond passe à 30 min ; il n'est
   **jamais supprimé** (Nuki ne relaie les changements faits dans l'appli qu'à la synchronisation quotidienne).

*Mode manuel* : si vous avez enregistré le webhook vous-même (outil OAuth d'une intégration Advanced API), collez le secret
dans les options : l'intégration se contente de recevoir et vérifier. Le webhook est retiré quand l'option est coupée ou
l'intégration supprimée. Le capteur diagnostic **Webhooks Nuki** indique l'état, le dernier message, le nombre reçus/rejetés
— jamais l'URL ni le secret.

## Famille et carte

Un profil **Famille** s'applique à des entités `person` : **chaque membre a son code**, attribué et affiché **localement**.
Si vous activez la notification, le membre reçoit un message sur son téléphone (`notify.mobile_app_*`) à chaque passage.

La **carte** (Leaflet + OpenStreetMap, embarquée dans l'intégration, aucun CDN, chargée à la demande) montre les logements
et la position des membres liés. Hors ligne, la liste des coordonnées et les liens restent disponibles.
La section carte de la carte principale est repliable ; la carte dédiée a son propre éditeur visuel.

## Cartes Lovelace

Les cartes sont enregistrées automatiquement (fichiers servis sous `/nuki_accesxa_static/…`), sans ajout manuel de ressource.

```yaml
# Carte principale : serrure, séjour, intervenants, carte repliable, journal
type: custom:nuki-accesxa-card
property: ma_maison          # facultatif : identifiant du logement
show_map: true
show_profiles: true
activity_count: 5
```

```yaml
# Calendrier : séjours en bandes (location) ou Planning des accès (maison principale)
type: custom:nuki-accesxa-calendar-card
mode: auto                    # auto | stays | plan
property: ma_maison           # maison principale : laquelle afficher (facultatif)
entities:
  - calendar.reservations_exemple   # location : entité calendrier du logement
show_profiles: true
show_occupancy: true
```

```yaml
# Carte : logements et famille
type: custom:nuki-accesxa-map-card
properties: [ma_maison]       # vide = tous
show_persons: true
show_links: true
zoom: 15
height: 280
```

```yaml
# Historique des passages d'un profil (ou de tous)
type: custom:nuki-accesxa-history-card
property: ma_maison          # facultatif
profile: all                 # ou l'identifiant d'un profil
limit: 50
```

## Vue d'ensemble et page Statut

```yaml
# Tous les logements d'un coup d'œil + onglet Statut
type: custom:nuki-accesxa-overview-card
view: homes        # ou status
days: 14           # frise de 7 ou 14 jours
show_locks: true
accent: "#03a9f4"  # facultatif
```

L'onglet **Logements** résume chaque logement : occupé ou libre, prochaine arrivée et départ, créneaux de ménage, une **frise
de 7 ou 14 jours** (séjours, arrivées, départs, ménage), l'état de la serrure et de la porte, la batterie et le nombre de codes
Keypad face à la limite. Aucun code ni nom de voyageur. L'onglet **Statut** donne la dernière synchronisation et la cadence,
la consommation de l'API Nuki (par minute et par heure, refus 429), les codes face à la limite (180 alerte, 190 blocage
logiciel, 200 limite Nuki), l'état des webhooks, les rotations en cours, les erreurs et les réparations en attente, avec un
bouton **Synchroniser maintenant** (administrateurs : il n'appelle que l'action `refresh`). Éditeur visuel, français / anglais,
thèmes clair et sombre.

![Vue d'ensemble — données fictives](docs/images/vue-ensemble-light.png)

![Page Statut — données fictives](docs/images/statut-light.png)

## Voir (et gérer) toutes les autorisations de la serrure

Par défaut l'intégration ne **touche** qu'aux codes `NA-…` qu'elle crée, mais elle **affiche** tout ce que l'API Nuki Web
expose pour la serrure :

| Catégorie | Source dans l'API | Détails visibles |
|---|---|---|
| Comptes de l'appli (type 0) | `GET /smartlock/{id}/auth` | nom, actif ou non, accès à distance, nombre d'utilisations, dernier usage, jours et horaires |
| Codes Keypad (type 13) | idem | nom, actif, dates et horaires, dernier usage ; **le code lui-même n'est jamais affiché** |
| Empreintes du Keypad 2 | propriété `fingerprints` d'un code Keypad | nombre et noms (locaux) ; voir la FAQ |
| Télécommandes Fob (type 2) | idem | nom, actif, dernier usage, actions du Fob ; **pas de batterie** dans l'API ; appairage **sur la serrure** seulement |
| Badges NFC (type 5) | idem | nom, actif, dernier usage |
| Utilisateurs du compte Nuki Web | `GET /account/user` | nom (local), e-mail **masqué**, nombre d'accès liés |

L'**onglet Autorisations** de la carte principale (visible des administrateurs) propose des filtres (catégorie, origine
*Nuki Accès XA* ou *Existante*, état, recherche par nom). Les codes gérés par l'intégration (voyageurs, profils) sont
marqués *Nuki Accès XA* et n'ont pas d'action manuelle. Pour les autorisations existantes, les actions
*désactiver / activer / supprimer* n'apparaissent que si vous activez, dans *Options → Réglages généraux*, **« Autoriser
l'activation, la désactivation et la suppression des autorisations existantes »**. Chaque action demande ensuite une
confirmation (boîte de dialogue), porte sur **une seule** autorisation (jamais en lot), passe par `confirm_unmanaged` et est limitée
à 5 modifications par heure pour les interrupteurs. Désactiver n'efface rien ; supprimer est définitif.

### Afficher un code à la demande (bouton œil)

Les codes restent **masqués (••••••) par défaut**. Un **administrateur** peut cliquer sur l'œil à côté d'un code (séjour en
cours, accès existant importé, onglet Autorisations) : l'action `reveal_code` lit le code **chez Nuki à ce moment-là**, la
carte l'affiche **30 secondes** avec un bouton **Copier**, puis le masque de nouveau. L'action refuse tout utilisateur non
administrateur (et tout appel sans utilisateur, comme une automatisation : le code resterait dans les traces). Le code n'est
**jamais** placé dans un état, un attribut, un événement, un journal ni les diagnostics (testé). L'option *Autoriser
l'affichage des codes (administrateurs)* (*Options → Réglages généraux*) est **activée par défaut** ; désactivée, l'œil
disparaît et les demandes sont refusées.

![Code révélé 30 s — données fictives](docs/images/profils-importes-code.png)

Les noms des comptes, empreintes et codes existants restent **dans Home Assistant** (option *Afficher les noms des
autorisations*) ; ils ne sont jamais envoyés ailleurs, sont absents des diagnostics et le journal d'activité les
attribue à l'autorisation concernée (`actor_name`, vide pour un non-administrateur).

## Entités

| Entité | Où | Rôle |
|---|---|---|
| `calendar` Réservations | logement en **location** | séjours (et créneaux des profils) |
| `sensor` Occupation, Prochaine arrivée, Arrivée réelle, Séjour en cours | logement en **location** | état de la location |
| `sensor` État du séjour | logement en **location** | `no_reservation`, `awaiting_checkin`, `checked_in`, `checked_out` ; attribut `source` (`automatic`, `door_code`, `early_checkout`), sans nom ni e-mail |
| `calendar` Planning des accès | **maison principale** | créneaux récurrents des profils rattachés (jamais de séjour) |
| `sensor` Présence famille ; `binary_sensor` Quelqu'un à la maison, une présence par membre | **maison principale** | nombre et liste des personnes à la maison (entités `person`) |
| `sensor` Dernière ouverture par, Dernière ouverture à | **maison principale** | profil ou personne (jamais un code) et heure du dernier passage |
| `binary_sensor` Occupé | logement | selon l'option *mode d'occupation* : après l'**arrivée réelle** (par défaut) ou pendant la fenêtre du calendrier |
| `sensor` Accès *\<profil\>* | profil | `active`, `pending`, `scheduled`, `suspended`, `expired` |
| `switch` *\<profil\>* | profil | activer / suspendre |
| `switch` Verrouillage auto quand tout le monde est parti ; `switch` Mode vacances | **maison principale** | une paire par maison (voir *Fonctions de la maison principale*) |
| `binary_sensor` *\<enfant\>* rentré(e) aujourd'hui ; `sensor` *\<enfant\>* dernier retour ; `sensor` Codes temporaires | **maison principale** | retour des enfants et nombre de codes temporaires actifs (jamais un code) |
| `sensor` Codes Keypad | logement / serrure | nombre de codes utilisés (limite 200, ou 100 sur Smart Lock 1.0 / 2.0 et Opener) |
| `sensor` Autorisations (total) ; Comptes de l'appli, Codes Keypad (tous), Empreintes, Télécommandes, Badges NFC | serrure | comptage par catégorie ; l'attribut `items` liste chaque autorisation (type, origine, état, dernier usage, planning, nombre d'empreintes) — **jamais le code** |
| `sensor` Accès existant *\<libellé\>* | serrure | **profil importé** : un code Keypad (avec empreintes), un compte de l'appli ou un badge NFC déjà chez Nuki ; état `active`, `disabled`, `scheduled`, `expired` ; attributs : empreintes, planning, dernier passage, type de profil / personne adoptés — **jamais le code** |
| `sensor` Télécommande *\<libellé\>* | serrure | dernier usage d'un Fob ; attributs : activée, nombre d'ouvertures, profil lié (liaison locale) |
| `sensor` Résumé (Assist) | serrure | phrase courte (« Serrure verrouillée, porte fermée, batterie 82 %… »), en français ou en anglais selon la langue de Home Assistant |
| `switch` *\<autorisation existante\>* | serrure | **uniquement si** l'option *Autoriser … les autorisations existantes* est activée (éteinte par défaut) : activer / désactiver un compte de l'appli, une télécommande ou un code manuel |
| `sensor` État de la serrure, État détaillé de la porte (diagnostic), Porte ouverte depuis, Batterie, Mode, Connexion Nuki Web, Dernière activité | serrure | état courant |
| `binary_sensor` En ligne, Batterie critique, Batterie du Keypad critique, Batterie du détecteur de porte critique, En charge, Porte, Porte ouverte alors que verrouillée | serrure | alertes |
| `sensor` Firmware, Matériel, Configuration, Autorisations, Compte Nuki Web | serrure / compte | diagnostic |
| `lock` Serrure | serrure | **facultative** (option *entité lock*, éteinte par défaut), nécessite `smartlock.action` ; jamais pour un Opener |
| `binary_sensor` Ring to Open, Mode continu | Opener | état de l'Opener |
| `switch` Ring to Open, Mode continu ; `button` Ouvrir (gâche électrique) | Opener | **uniquement si** l'option *Actions Opener* est activée |
| `binary_sensor` Porte restée ouverte ; `sensor` Dernière ouverture de la porte ; `button` Acquitter / Reporter | logement (**les deux types**) | surveillance de la porte (voir *Porte restée ouverte*) |
| `binary_sensor` Code ménage actif ; `sensor` Prochain ménage ; `button` Préparer le message d'accueil | logement en **location** | code ménage automatique et message d'accueil (options désactivées par défaut) |
| `sensor` Webhooks Nuki | compte | diagnostic : `disabled`, `not_authorized`, `no_url`, `registered`, `active`, `manual`, `error` ; dernier message, compteurs |
| `switch` Mode nuit | **maison principale** | active la sécurité de nuit (désactivé par défaut) ; attributs : plage, seuil de porte ouverte, dernier résultat |
| `sensor` Bilan de la semaine ; `sensor` Entrées (7 jours) | **maison principale** | date du dernier bilan (attribut `report` : compteurs et libellés de profils) ; nombre d'entrées identifiées |
| `sensor` Batterie : jours restants (estimé) ; Batterie : remplacement estimé | serrure (diagnostic) | estimation par régression ; inconnu tant que l'historique est trop court |

## Événements

| Événement | Moment | Contenu principal |
|---|---|---|
| `nuki_accesxa_arrival` | début d'un séjour | logement, dates, nuits, `location` |
| `nuki_accesxa_departure` | fin d'un séjour | idem ; après un départ anticipé : `early_checkout: true` et `checked_out` |
| `nuki_accesxa_guest_arrived` | première ouverture avec le code d'un séjour | `arrived`, dates, `location` |
| `nuki_accesxa_profile_access` | passage d'un profil | type, libellé, membre, heure, action, `location` |
| `nuki_accesxa_code_created` | code créé chez Nuki | type, validité, `location`, `turnover` (ménage entre séjours) |
| `nuki_accesxa_activity` | entrée du journal Nuki | type, action, date, logements concernés |
| `nuki_accesxa_invalid_code` | tentative Keypad refusée (code, empreinte ou badge) | nombre dans la fenêtre, méthodes, horodatages ; **jamais le code saisi** |
| `nuki_accesxa_unmanaged_auth_created` | nouvelle autorisation hors intégration | type, catégorie ; le nom seulement si l'option d'affichage est active |
| `nuki_accesxa_door_left_open` | porte ouverte plus longtemps que le seuil | durée, seuil, serrure ; une fois par période d'ouverture |
| `nuki_accesxa_door_locked_open` | porte ouverte alors que la serrure est verrouillée | état de la porte et de la serrure |
| `nuki_accesxa_fob_used` | télécommande utilisée | identifiant, dernier usage, profil lié ; le nom seulement si l'option d'affichage est active |
| `nuki_accesxa_ring` | sonnerie détectée par un Opener | appareil, heure, `suppressed` (sonnerie coupée), logements |
| `nuki_accesxa_family_presence` | un membre arrive / part (maison principale) | logement, personne, `arrived` / `left`, `someone_home` ; ni code, ni nom Nuki |
| `nuki_accesxa_child_home` / `nuki_accesxa_child_late` | retour d'un enfant / pas encore rentré (maison principale) | logement, personne, `method`, `late` ou `expected` ; ni code, ni nom Nuki |
| `nuki_accesxa_auto_lock` | verrouillage automatique (maison principale) | `result` : `locked`, `failed`, `door_open` ou `visitor` |
| `nuki_accesxa_temp_code` | code temporaire (maison principale) | `type` : `created`, `used`, `used_deleted`, `expired`, `deleted` ; clé locale, jamais le code |
| `nuki_accesxa_vacation` | mode vacances (maison principale) | `type` : `started` ou `ended` |
| `nuki_accesxa_household_alert` | visite manquée ou passage hors créneau (maison principale) | `type`, logement, profil, créneau ; ni code, ni nom Nuki |
| `nuki_accesxa_night` | sécurité de nuit (maison principale) | `type` : `entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical` ; libellé de profil, heure, `photo` (booléen) ; ni code, ni nom |
| `nuki_accesxa_cleaner_code` | code ménage automatique (location) | `type` : `created`, `deleted`, `skipped`, `restored`, `regenerated` ; clé du séjour, jamais le code |
| `nuki_accesxa_weekly_report` | bilan de la semaine envoyé | logement, `report` (compteurs et libellés de profils) |
| `nuki_accesxa_battery_forecast` | rappel de batterie à l'avance | serrure (4 derniers chiffres), `pct`, `days`, `date` |

`location` contient `address`, `latitude`, `longitude` et `links` (`google_maps`, `waze`, `apple_maps`). Les événements ne contiennent
**jamais** le code.

## Services

| Service | Rôle |
|---|---|
| `refresh` / `sync_lock` | relancer la synchronisation |
| `cleanup_orphans` | supprimer les codes voyageurs orphelins |
| `get_code` / `regenerate_code` | lire / régénérer le code d'un séjour (administrateur) |
| `early_checkout` | départ anticipé : arrête maintenant le code du séjour en cours, marque le séjour parti (événement de départ), jamais recréé ensuite ; aussi en bouton sur la carte (administrateur) |
| `reveal_code` | lire à la demande le code d'une autorisation Keypad (utilisateur administrateur, option activée) |
| `get_access_info` | code, adresse et liens pour un message d'accueil (administrateur) |
| `create_profile` / `update_profile` / `delete_profile` | gérer les profils (`calendar_entity`, `keep_code`, `title_filter` pour un code piloté par un calendrier) |
| `set_profile_enabled` | activer ou suspendre un profil |
| `list_profiles` / `get_profile_history` | lecture locale |
| `create_temporary_code` / `delete_temporary_code` | code temporaire `NA-TMP-…` (durée, libellé, usage unique) ; le code n'est renvoyé qu'à un administrateur (maison principale) |
| `retry_temporary_code` | recréer un code temporaire absent de Nuki (même libellé, durée restante, nouveau code) ; administrateur |
| `acknowledge_door_open` | acquitter ou reporter les rappels de porte restée ouverte |
| `skip_cleaner_code` / `regenerate_cleaner_code` | ignorer ou rétablir un créneau de ménage / en régénérer le code (location) |
| `render_welcome_message` | produire le message d'accueil d'un séjour (réponse de service ; code seulement pour un administrateur qui le demande) |
| `set_vacation_mode` | activer / terminer le mode vacances, avec dates, liste à garder et `dry_run` (maison principale, administrateur) |
| `mark_child_home` | déclarer à la main le retour d'un enfant (maison principale, administrateur) |
| `extend_profile_access` | prolonger de N jours la date de fin d'un profil (maison principale, administrateur) |
| `adopt_authorization` | rattacher (ou libérer) un accès Nuki existant à un type de profil / une personne HA, **en local seulement** |
| `link_fob` | lier (ou détacher) une télécommande à un profil, **en local seulement** |
| `lock_action` | verrouiller / déverrouiller / ouvrir (**explicite**, `smartlock.action`) ; refusé pour un Opener |
| `opener_action` | Opener : `activate_rto`, `deactivate_rto`, `electric_strike`, `activate_cm`, `deactivate_cm` (option *Actions Opener*) |
| `get_activity_log` / `list_authorizations` | lectures Nuki |
| `create_keypad_code` / `update_authorization` / `delete_authorization` | gestion directe des autorisations |
| `set_lock_config` | réglages de la serrure |
| `send_weekly_report` | envoyer le bilan de la semaine maintenant et le renvoyer en réponse (maison principale, administrateur) |
| `delete_entry_photos` | effacer toutes les photos d'entrée (une maison ou toutes) |

Les services qui lisent ou écrivent un code sont **réservés aux administrateurs**.

## Blueprints

Quinze blueprints d'automatisation sont fournis dans [`blueprints/automation/nuki_accesxa/`](blueprints/automation/nuki_accesxa)
(HACS n'installe pas les blueprints : importez-les par leur adresse). Chaque nom porte une étiquette : **🏠 Maison principale**, **🧳 Location** ou **🔑 Tous types**. Noms, descriptions et entrées sont bilingues, et chacun
propose une entrée *Langue du message* (français par défaut).

Chaque blueprint existe aussi **en allemand, en italien et en néerlandais**, dans des fichiers séparés : [`de/`](blueprints/automation/nuki_accesxa/de), [`it/`](blueprints/automation/nuki_accesxa/it) et [`nl/`](blueprints/automation/nuki_accesxa/nl) (même nom de fichier, même logique). Nom, description, entrées, libellés des options et textes des notifications y sont dans la langue du dossier ; l'entrée *Langue du message* y propose les cinq langues et vaut par défaut la langue du dossier. Les boutons d'import ci-dessous visent la version bilingue.

| Blueprint | Rôle | Importer |
|---|---|---|
| Batterie faible | prévient quand la batterie de la serrure ou du Keypad est critique, puis rappelle tous les N jours | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Flow_battery.yaml) |
| Message d'accueil | compose le message (code, adresse, liens Google Maps / Waze / Plans) à la création du code, à l'arrivée ou **entre deux séjours pour l'agent d'entretien**, et le passe à **votre** action d'envoi | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fwelcome_message.yaml) |
| Code ménage par séjour | prévient quand le code ménage d'un séjour est créé, mis à jour, supprimé, ignoré ou régénéré (**sans le code**) | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fcleaner_code.yaml) |
| Rappel de fin d'accès | prévient N jours avant la date de fin d'un profil d'accès | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fprofile_expiry_reminder.yaml) |
| Arrivée ou départ d'un membre de la famille | notification quand une personne arrive ou part, et quand plus personne n'est à la maison | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Ffamily_presence.yaml) |
| Retour des enfants | notification au retour d'un enfant et alerte « pas encore rentré » (un seul enfant ou tous) | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fchild_return.yaml) |
| Verrouillage automatique à la sortie | prévient quand la porte a été verrouillée, n'a pas pu l'être, est restée ouverte ou qu'une personne de passage est estimée à l'intérieur | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fauto_lock.yaml) |
| Visite manquée ou passage hors créneau | prévient quand un médecin, un infirmier, le ménage ou le gardien n'est pas venu, ou qu'un accès sert hors créneau | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fhousehold_alert.yaml) |
| Tentatives Keypad refusées | alerte après N codes, empreintes ou badges refusés dans une fenêtre (seuil et durée réglables) | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Finvalid_code.yaml) |
| Nouvelle autorisation hors intégration | prévient quand un compte, un code ou un badge est créé depuis l'application Nuki | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Funmanaged_auth.yaml) |
| Porte restée ouverte | prévient quand la porte reste ouverte plus longtemps que le seuil (5 min par défaut, réglable) | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fdoor_left_open.yaml) |
| Porte ouverte alors que verrouillée | prévient d'un état inhabituel (porte forcée ou détecteur à recaler) | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fdoor_locked_open.yaml) |
| Télécommande utilisée | déclenche une scène, une arrivée ou une notification à l'usage d'un Fob | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Ffob_used.yaml) |
| Sonnerie (Opener) | notification, carillon ou caméra quand ça sonne à l'interphone (option : seulement si la sonnerie est coupée ; option : bouton **Créer un code 2 h** sur la notification, maison principale) | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fring.yaml) |
| Sécurité de nuit | réagit à `nuki_accesxa_night` : lumière, sirène, caméra ou message au début de la nuit, à chaque entrée et si la porte reste ouverte | [![Importer](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnight_security.yaml) |

## Exemples d'automatisations

Toutes les valeurs ci-dessous (adresse, coordonnées, identifiants) sont **fictives**.

### Message d'accueil au début du séjour

```yaml
automation:
  - alias: "Message d'accueil voyageur"
    triggers:
      - trigger: event
        event_type: nuki_accesxa_arrival
    actions:
      - action: nuki_accesxa.get_access_info
        data:
          property_id: "{{ trigger.event.data.property_id }}"
          reservation_key: "{{ trigger.event.data.reservation_key }}"
        response_variable: acces
      - action: notify.notify
        data:
          message: >-
            Bienvenue ! Adresse : {{ acces.location.address }}.
            Code du Keypad : {{ acces.code }}.
            Itinéraire : {{ acces.location.links.google_maps }}
            (Waze : {{ acces.location.links.waze }}).
```

### Un membre de la famille est arrivé

```yaml
automation:
  - alias: "Passage d'un proche"
    triggers:
      - trigger: event
        event_type: nuki_accesxa_profile_access
        event_data:
          kind: family
    actions:
      - action: notify.mobile_app_exemple
        data:
          message: "{{ trigger.event.data.member_name }} est entré(e) à {{ now().strftime('%H:%M') }}."
```

### Adresse de test (données de démonstration)

```yaml
# Exemple d'emplacement saisi dans la configuration d'un logement — valeurs fictives
address: "12 rue de l'Exemple, 00000 Ville-Exemple"
location:
  latitude: 48.0000
  longitude: 2.0000
```

## Captures

*Données de démonstration, aucune information réelle.*

![Cartes — thème clair](docs/images/cards-light.png)

![Onglet Autorisations — données fictives](docs/images/autorisations-light.png)
*Onglet Autorisations (données de démonstration fictives) : comptes, codes, empreintes, télécommandes, badges NFC, origine et état.*

![Cartes — thème sombre](docs/images/cards-dark.png)

![Carte des logements](docs/images/map-card.png)

![Historique des accès — données fictives](docs/images/historique-light.png)
*Carte historique des passages (données de démonstration fictives) : date, intervenant, méthode (code, empreinte, télécommande ou porte).*

![Détecteur de porte — données fictives](docs/images/porte-light.png)
*Carte principale (données de démonstration fictives) : porte ouverte depuis 8 min, alerte « ouverte et verrouillée ».*

![Nuki Opener — données fictives](docs/images/opener-light.png)
*Carte principale d'un Opener (données fictives) : Ring to Open actif, mode continu, dernière sonnerie (coupée), boutons
d'action (option activée), pastille « Temps réel » des webhooks.*

![Photos, nuit, bilan, batterie — données fictives](docs/images/veille-photos-nuit-bilan-light.png)
*Carte principale (données fictives) : mode nuit, photo à chaque entrée, dernières entrées avec vignettes, bilan de la semaine et batterie anticipée.*

![Historique avec photos — données fictives](docs/images/historique-photos-light.png)
*Carte historique (données fictives) : une vignette pour chaque entrée photographiée (administrateurs).*

![Surveillance — thème sombre, données fictives](docs/images/veille-photos-nuit-bilan-dark.png)
*Même carte en thème sombre (données fictives).*

![Ménage entre séjours — données fictives](docs/images/menage-calendrier-light.png)
*Carte calendrier (données fictives) : séjours en bandes et créneaux de ménage entre deux séjours en vert.*

## FAQ

**Ma serrure n'est rattachée à aucun logement : apparaît-elle ?** Oui. Toute serrure ou tout Opener de votre compte Nuki est créé automatiquement (appareil, état, batterie, capteurs, entité serrure/Opener selon vos options) au rafraîchissement suivant ; vous pouvez la rattacher à un logement plus tard dans les options, sans doublon. Les entités d'autorisations n'existent que pour une serrure rattachée.

**Faut-il un Bridge ?** Non pour un Smart Lock Pro (Wi-Fi intégré). Il en faut un pour un modèle plus ancien sans Wi-Fi.

**Mes codes existants sont-ils touchés ?** Non. Seuls les codes dont le nom commence par `NA-` (préfixe configurable) et de type
Keypad sont gérés ; les autres sont **affichés** (onglet *Autorisations*) mais jamais modifiés ni supprimés, sauf si vous activez
l'option de gestion des autorisations existantes et confirmez chaque action.

**Je ne vois pas mes comptes de l'appli et mes empreintes.** Ils apparaissent dans l'onglet *Autorisations* de la carte et dans les capteurs
*Comptes de l'appli*, *Codes Keypad (tous)*, *Empreintes*, *Télécommandes* et *Badges NFC*. Si la liste est vide, vérifiez que le jeton a la portée
`smartlock.auth` ; pour les utilisateurs du compte, la portée `account` (sinon la liste d'utilisateurs reste vide, sans erreur).

**Que montre l'API pour les empreintes ?** Uniquement la propriété `fingerprints` d'une autorisation de type *code Keypad* (13) : un objet
`{identifiant de l'empreinte : nom}`. Il n'existe **aucune ressource « empreinte »** dans l'API Nuki Web : pas de liste séparée, pas de date de
dernier usage ni d'activation par empreinte, pas d'ajout ni de suppression d'une empreinte isolée (à faire dans l'application Nuki). L'intégration
affiche donc, pour chaque code Keypad, le **nombre** d'empreintes (icône ✋) et leurs noms (locaux) ; désactiver le code désactive aussi ses empreintes.
Dans le journal d'activité, une ouverture par empreinte est reconnue grâce au champ `source` (2).

**Pourquoi un compte de l'appli n'a-t-il pas de code ?** Seuls les codes Keypad (type 13) portent un `code` ; il n'est de toute façon jamais affiché ici.

**Gardien d'animaux, voisins, inconnus : comment faire ?** Créez un calendrier Home Assistant (par exemple *Calendrier local* nommé « Accès maison »)
et ajoutez un événement par visite, avec un titre simple. Puis, dans *Options → Ajouter un profil d'accès*, un profil par cas, tous sur ce calendrier :
- **Gardien d'animaux** (type *Gardien*) : filtre « animaux », option *Garder le même code* décochée. Chaque séjour de vacances (« Garde animaux ») reçoit un **nouveau code**,
  créé 2 jours avant puis supprimé.
- **Voisins** (type *Amis*) : filtre « voisins », option **Garder le même code entre les événements** cochée. Ils gardent **toujours le même code**, qui ne fonctionne que pendant
  les événements « Voisins » (désactivé chez Nuki le reste du temps).
- **Inconnus** (type *Personnalisé*) : filtre « visite », option décochée : un **nouveau code à chaque événement**. Pour une visite le jour même, l'action
  `create_temporary_code` suffit (de 5 minutes à 24 heures).
Pendant les vacances, le mode vacances peut suspendre les autres accès tout en gardant (liste « à garder actif ») ceux-ci. Le **Keypad sans NFC** fonctionne aussi :
l'intégration ne crée que des codes Keypad (type 13), disponibles sur le Keypad, le Keypad 2 et le Keypad 2 NFC ; seules les empreintes sont réservées au Keypad 2.

**Combien de codes ?** Sur une Smart Lock 3.0, 4e ou 5e génération, le Keypad accepte 200 codes ; l'intégration s'arrête à **190**
pour garder une marge (alerte à 180). Sur une Smart Lock 1.0 / 2.0 et sur l'Opener, la limite Nuki est de **100** codes : arrêt à **95**,
alerte à 90. La limite est choisie serrure par serrure d'après le type d'appareil renvoyé par Nuki
([source : aide Nuki, tableau « Maximum number of users »](https://help.nuki.io/hc/en-001/articles/5543038254353)).

**Et si Airbnb ou Booking renvoie un calendrier vide ?** Un code voyageur n'est supprimé que si sa réservation manque à
**3 synchronisations réussies d'affilée** (réglable de 1 à 10 dans *Configurer → Réglages*). Un séjour **en cours ou qui commence
dans les 24 h** n'est jamais supprimé pour cette seule raison : une réparation « Réservation disparue du calendrier pendant un séjour » apparaît
et le code expire de lui-même à la date prévue. Si Nuki accepte une suppression sans l'appliquer, l'intégration le vérifie au cycle
suivant, réessaie avec un délai croissant (15 min, 30 min… jusqu'à 24 h) et ouvre une réparation après 3 échecs.

**Pourquoi le code n'apparaît-il pas tout de suite ?** L'API Nuki est asynchrone : un code créé devient visible environ 15 à 20 s
plus tard. L'intégration attend et évite les doublons.

**Le nom d'un intervenant est-il envoyé à Nuki ?** Non. Nuki ne voit que `NA-MEN-1a2b3c4d`. Les libellés et personnes restent dans Home Assistant.

**Puis-je ouvrir ma porte depuis Home Assistant ?** Seulement si vous activez l'entité `lock` (ou le service `lock_action`) avec un jeton
ayant la portée `smartlock.action`. C'est désactivé par défaut.

**Où lire un PIN ?** Bouton œil des cartes (30 s, copiable), ou `reveal_code` / `get_code` / `get_access_info`, réservés aux administrateurs (option *Autoriser l'affichage des codes*).


**Comment être prévenu d'une série de codes refusés ?** L'événement `nuki_accesxa_invalid_code` part à chaque refus (code, empreinte ou badge, **jamais le code saisi**). Un problème de réparation et une notification apparaissent au franchissement du seuil (3 refus en 10 min par défaut, réglable dans les options). Importez aussi le blueprint *Tentatives Keypad refusées*.

**Que se passe-t-il si quelqu'un crée un accès dans l'application Nuki ?** Au cycle suivant, l'événement `nuki_accesxa_unmanaged_auth_created` part, une notification persistante et un problème de réparation apparaissent, et le blueprint *Nouvelle autorisation hors intégration* peut vous prévenir. L'intégration n'y touche pas. Le premier cycle après l'installation (ou l'ajout d'une serrure) n'émet rien : il enregistre seulement les identifiants déjà présents.


**Le détecteur de porte est-il géré ?** Oui, dès qu'il est appairé (accessoire *Nuki Door Sensor* ou détecteur intégré au Smart Lock Pro 5 : l'API ne distingue pas les deux). Vous avez un `binary_sensor` porte, un capteur d'état détaillé, l'heure de début d'ouverture, une alerte « porte ouverte depuis X min » (seuil dans les options, 5 min par défaut) et une alerte « porte ouverte alors que verrouillée ». Les réglages d'auto-verrouillage se font avec le service existant `set_lock_config`. L'API Web ne permet pas d'activer le détecteur, d'en régler la sensibilité ni le délai « porte restée ouverte ». Sur une installation déjà en place, le capteur porte était désactivé par défaut : réactivez-le dans le registre des entités si besoin.

**Puis-je appairer une télécommande (Fob) depuis Home Assistant ?** Non : l'appairage se fait sur la serrure, dans l'application Nuki. Une fois appairée, la télécommande apparaît dans l'onglet *Autorisations* (icône télécommande), avec un capteur de dernier usage. L'API n'expose **pas** sa batterie. Un appui est détecté surtout par l'avancement de `lastActiveDate` ; le journal Nuki porte souvent un *bouton* sans identifiant, ce qui ne permet pas de le distinguer du bouton du corps de serrure. Le service `link_fob` associe une télécommande à un profil (famille, etc.) uniquement dans Home Assistant. Le blueprint *Télécommande utilisée* peut lancer une scène ou une arrivée.

**L'intégration fonctionne-t-elle hors ligne ?** Non : elle dépend de l'API Nuki Web (`connectivity: cloud`).

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| « Jeton refusé » / réparation d'authentification | jeton expiré ou révoqué | *Reconfigurer* ou relancer l'authentification avec un nouveau jeton |
| Erreur 403 | portée manquante | ajouter `smartlock.auth`, `smartlock.log` (et `smartlock.action` si besoin) |
| Erreur 429 | trop de requêtes (≈ 100/min) | l'intégration ralentit seule ; augmenter les intervalles |
| Erreur 402 / 426 | fonction non incluse dans l'abonnement Nuki Web | mettre le compte à niveau |
| Code absent du Keypad | synchronisation pas encore passée | attendre 20 s, ou service `sync_lock` |
| Pas d'arrivée réelle | journal pas encore lu, ou ouverture sans code | vérifier la portée `smartlock.log` ; l'événement vient de la première ouverture par le code du séjour |
| Carte vide | pas de réseau vers OpenStreetMap (tuiles) | la liste des coordonnées et les liens restent affichés |
| Réparation « limite de codes bientôt atteinte » | 180 codes ou plus sur la serrure (blocage des nouveaux codes à 190) | supprimer les codes inutilisés dans l'onglet *Autorisations* ou l'application Nuki |
| Réparation « Calendrier injoignable » | calendrier ou flux iCal illisible (codes laissés intacts) | bouton **Corriger** de la réparation : choisir un autre calendrier ou une autre URL iCal |
| Entités « indisponibles » d'un ancien logement | logement ou serrure retiré de la configuration | rechargez l'intégration : elles sont retirées du registre automatiquement |

Pour un rapport de bug, joignez les **diagnostics** de l'intégration (jeton, adresse, noms et PIN sont masqués).

## Désinstallation

Supprimez l'intégration dans *Appareils et services*, puis le dossier ou le dépôt HACS. Les codes `NA-…` encore présents sur
la serrure ne sont pas supprimés automatiquement : utilisez `cleanup_orphans` **avant** de retirer l'intégration, ou
supprimez-les dans l'application Nuki.

## Limites connues

- Webhooks Nuki : seulement avec une intégration **Nuki Advanced API** (scope `webhook.decentral`) ; sinon interrogation
  périodique. Les changements faits dans l'appli Nuki n'arrivent qu'à la synchronisation quotidienne.
- Opener : pas d'écriture de `openerAdvancedConfig` (suppression de sonnerie, durées) ; réglez-les dans l'appli Nuki.
- Un code Keypad ne se met pas à jour instantanément (API asynchrone, ≈ 16 s).
- La carte utilise un service tiers côté navigateur : les tuiles OpenStreetMap. La bibliothèque Leaflet est embarquée dans l'intégration (aucun CDN).
- Pas d'ajout de code pour les serrures sans Keypad ; les jours/horaires sont ceux de l'API Nuki.
- Les profils pilotés par un calendrier suivent l'événement en cours ou le prochain (60 jours d'avance). Sans l'option *Garder le même code*, le code est supprimé entre deux événements.
- Veille : le **Keypad n'a pas de pourcentage** dans l'API Nuki (indicateur critique seulement, pas d'estimation) ; le **clip Frigate** n'est pas repris (instantané, sinon caméra) ; le verrouillage de nuit n'a lieu que **porte fermée** et ne déverrouille jamais ; l'alerte « porte ouverte trop longtemps » exige un détecteur de porte ; les photos sont **facultatives** et privées ; les séjours de voyageurs ne sont pas enregistrés.

## État de la vérification

- Passent : 353 tests Python purs (`pytest` : modules, client API contre un faux serveur, bilinguisme des traductions,
  des cartes et des blueprints), 124 tests avec un **vrai Home Assistant** (`tests_ha`, serveur Nuki et calendrier simulés :
  flux, réauthentification, notifications et événements, WebSocket, révélation des codes), `pyflakes`,
  `node --check` sur les cartes, validité JSON/YAML, contrôle de confidentialité.
- Couverture de lignes mesurée : 98 %, chaque module au-dessus de 95 % (objectif Silver : **atteint**, auto-évaluation) ; `mypy` strict : 0 erreur. `hassfest` et la validation HACS tournent en CI.
- Les tests automatiques n'exercent les actions réelles sur la serrure (verrouiller, déverrouiller, créer un code) **qu'en simulation**. L'intégration est néanmoins utilisée sur une Smart Lock Pro réelle.
- L'échelle de qualité (`quality_scale.yaml`) est une **auto-évaluation**, pas une certification.

## Confidentialité et sécurité

Le jeton n'est jamais journalisé ni exposé ; il n'est stocké que dans l'entrée de configuration. Les codes sont conservés
dans le stockage de Home Assistant (retenus avant l'appel à l'API pour reprise après un arrêt), visibles seulement par un
administrateur (à la demande, par le bouton œil / `reveal_code` : jamais dans les états, attributs, événements, journaux ni
diagnostics). Les diagnostics masquent jeton, adresses, coordonnées, libellés et personnes. Voir [SECURITY.md](SECURITY.md).

## Développement

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
pytest -q
pyflakes custom_components tests

# Banc Home Assistant complet (assistant de configuration, démarrage, réparations) :
pip install -r requirements_test_ha.txt
python -m pytest tests_ha -q
```

Documentation : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/API_COVERAGE.md](docs/API_COVERAGE.md) ([EN](docs/API_COVERAGE.en.md)) ·
[docs/RESEARCH.md](docs/RESEARCH.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md).

## Ils en parlent

Un grand merci aux sites qui ont présenté Nuki Accès XA le 9 décembre 2026 ! 🙏

- 🇩🇪 **SmarthomeAssistent** — [Nuki Accès XA | Keypad-Codes in Home Assistant automatisch](https://www.smarthomeassistent.de/nuki-acces-xa-home-assistant-keypad-codes/) (9 décembre 2026)
- 🇩🇪 **simon42** — [Nuki Keypad: Gästecodes in Home Assistant automatisch](https://www.simon42.com/nuki-keypad-codes-home-assistant-automatisch/) (9 décembre 2026)
- 🇮🇹 **SmartDomotica** — [Home Assistant, arriva Nuki Accès XA: codici Keypad automatici per gli ospiti](https://www.smartdomotica.it/news/nuki-acces-xa-codici-keypad-automatici-ospiti) (9 décembre 2026)
- 🇳🇱 **Slimme Woning** — [Nuki-keypad maakt voortaan zelf gastcodes voor gasten van je vakantiewoning](https://slimme-woning.nl/nuki-keypad-gastcodes/) (9 décembre 2026)
- 🇳🇱 **Tink** — [Nuki keypad gastcodes automatisch aanmaken](https://www.tink.nl/blog/nuki-keypad-gastcodes-home-assistant/) (9 décembre 2026)

## Licence

[MIT](LICENSE) © Xavier Descamps (XAV59213). Images produit © Nuki Home Solutions. Bibliothèque tierce embarquée : [Leaflet 1.9.4](https://leafletjs.com) © Volodymyr Agafonkin, licence BSD 2-Clause ([custom_components/nuki_accesxa/frontend/leaflet/LICENSE](custom_components/nuki_accesxa/frontend/leaflet/LICENSE)).
