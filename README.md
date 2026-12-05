# Nuki Accès XA

Intégration Home Assistant (HACS) pour **logements en location** équipés de **Nuki Smart Lock Pro 5 + Keypad 2 NFC** : un code Keypad par séjour, créé automatiquement avant l'arrivée et **supprimé au départ**, sans jamais atteindre la limite de 200 codes.

> ⚠️ **v0.1 expérimentale.** L'API codes a été validée sur une serrure réelle ; l'intégration n'a pas encore été installée de bout en bout sur une instance Home Assistant de production. Intégration communautaire, non officielle, non affiliée à Nuki Home Solutions GmbH.

## Fonctions
- Source de réservations **recommandée** : un **calendrier Home Assistant** (entité `calendar.*`). Les URL iCal (Airbnb, Booking…) restent une option secondaire.
- Création du code à J-x, marges avant/après, heures d'arrivée/départ par défaut (événements « jour entier »).
- Suppression au départ, nettoyage des codes orphelins, **garde-fou** (seuil logiciel 190 / limite matérielle 200, plus anti-suppression massive).
- Multi-logements, plusieurs serrures par logement.
- Entités : `calendar`, `sensor` (occupation, prochaine arrivée, nombre de codes), `binary_sensor` (occupé).
- Événements : `nuki_accesxa_arrival`, `nuki_accesxa_departure`.
- Services : `refresh`, `cleanup_orphans`, `regenerate_code`, `get_code`.
- Confidentialité : aucun code ni nom de voyageur dans les logs ni les attributs ; les codes Nuki sont nommés `NA-xxxxxxxx` (préfixe `NA-`, pour Nuki Accès XA ; l'ancien préfixe `NL-` n'est plus utilisé).

## Prérequis
1. Un compte **Nuki Web** avec la serrure activée pour Nuki Web (application Nuki → paramètres de la serrure).
2. Un **jeton d'API** : sur [web.nuki.io](https://web.nuki.io), menu **API**, puis **Jetons d'API**. Créez un jeton avec les portées `smartlock`, `smartlock.auth` et `smartlock.log`.
3. Un Keypad appairé à la serrure.
4. Un **calendrier Home Assistant** (`calendar.*`) contenant les séjours (calendrier local, Google Agenda, etc.).

> Les codes sont gérés via l'API Nuki Web (`api.nuki.io`) : Matter ne permet pas de gérer les codes Nuki. Après une création, comptez **environ 15 secondes** (parfois un peu plus) avant que le code apparaisse côté Nuki. L'API est limitée en débit (≈ 4 req/s, 100/min, 1000/h d'après le support Nuki) ; l'intégration reste très en dessous.

## Installation via HACS (dépôt personnalisé)

1. Ouvrez **HACS**.
2. Menu **⋮** (en haut à droite) → **Dépôts personnalisés**.
3. URL : `https://github.com/XAV59213/nuki_accesxa`
4. Catégorie : **Intégration**.
5. Ajouter, puis recherchez **Nuki Accès XA** et choisissez **Télécharger**.
6. **Redémarrez Home Assistant**.

Installation manuelle : copiez le dossier `custom_components/nuki_accesxa` dans `/config/custom_components/`, puis redémarrez.

## Configuration
Paramètres → Appareils et services → Ajouter une intégration → **Nuki Accès XA** :

1. Collez le jeton d'API Nuki Web.
2. Créez un logement : serrures, **calendrier Home Assistant** (recommandé), éventuellement une URL iCal, heures d'arrivée/départ, marges.
3. Terminez, ou ajoutez un autre logement.

Options ultérieures : ajouter / modifier / supprimer un logement, préfixe des codes, notifications.

### Du calendrier Home Assistant au séjour
Chaque événement du calendrier HA choisi devient une réservation :
- le **titre** identifie l'événement en interne (il n'est pas affiché dans les entités Nuki Accès XA, qui montrent un titre neutre « Séjour ») ;
- le **début** et la **fin** définissent la fenêtre du séjour (le code Keypad est valable sur cette période, élargie des marges) ;
- un événement **jour entier** reçoit les heures d'arrivée et de départ par défaut (16:00 / 10:00, réglables par logement).

## Exemple d'automatisation (envoi du code)
```yaml
trigger:
  - platform: calendar
    event: start
    entity_id: calendar.gite_reservations
    offset: "-24:00:00"
action:
  - action: nuki_accesxa.get_code
    data: {property_id: gite, reservation_key: "{{ trigger.calendar_event.uid }}"}
    response_variable: r
  - action: notify.mobile_app
    data: {message: "Code du séjour : {{ r.code }}"}
```

## Développement
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pytest
```
Les tests couvrent les modules purs (codes, iCal, rotation) et le client API ; les plateformes Home Assistant ne sont pas encore couvertes.

## Licence
MIT. Voir `LICENSE` et `docs/RESEARCH.md` (licences des projets étudiés).
