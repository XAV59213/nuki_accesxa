**🇫🇷 Français** · [🇬🇧 English](https://github.com/XAV59213/nuki_accesxa/blob/main/README.en.md) · [🇩🇪 Deutsch](https://github.com/XAV59213/nuki_accesxa/blob/main/README.de.md) · [🇮🇹 Italiano](https://github.com/XAV59213/nuki_accesxa/blob/main/README.it.md) · [🇳🇱 Nederlands](https://github.com/XAV59213/nuki_accesxa/blob/main/README.nl.md) — *Interface, cartes et notifications en français, English, Deutsch, Italiano et Nederlands ; blueprints bilingues français / anglais et versions en allemand, italien et néerlandais.*

# Nuki Accès XA

<img src="docs/images/logo.png" alt="Logo Nuki Accès XA" height="56">

Gestion des **codes Keypad Nuki** pour la **résidence principale** et les **logements en location**, via l'API Nuki
Web (Smart Lock Pro 5 + Keypad 2 NFC).

- **Location** : un code par séjour, créé avant l'arrivée, supprimé au départ ; arrivée réelle détectée par le journal.
- **Maison principale** : famille, soignants, amis et services (ménage, gardien) : présence, dernière ouverture, planning des accès, profils récurrents (ménage, médecin, infirmière, gardien, amis, famille) avec
  jours, horaires, dates, suspension et historique des passages.
- **Famille** : un code par personne Home Assistant, passage attribué localement, notification mobile optionnelle.
- **Cartes** Lovelace : serrure et intervenants, calendrier des séjours et des créneaux, carte géographique, historique des passages.
- **Messages d'accueil** : adresse et liens Google Maps / Waze / Apple Plans dans `get_access_info` et les événements.
- Aucun nom de personne n'est envoyé à Nuki ; limite de 190 codes ; services, diagnostics, réparations.

Nécessite un jeton d'API Nuki Web (portées `smartlock`, `smartlock.auth`, `smartlock.log`).
Documentation complète : [README](https://github.com/XAV59213/nuki_accesxa#readme).

> Projet communautaire indépendant, non affilié à Nuki Home Solutions GmbH.

---

**🇬🇧 English**

Manage **Nuki Keypad codes** for a **main residence** and **rental properties** through the Nuki Web API (Smart Lock Pro 5 +
Keypad 2 NFC).

- **Rentals**: one code per stay, created before arrival, deleted at departure; actual arrival detected from the log.
- **Primary home**: family, carers, friends and services (cleaning, caretaker): presence, last opening, access plan, recurring profiles (cleaning, doctor, nurse, caretaker, friends, family) with days, times,
  dates, suspension and passage history.
- **Family**: one code per Home Assistant person, passage attributed locally, optional mobile notification.
- Lovelace **cards**: lock and visitors, calendar of stays and slots, geographic map, passage history.
- **Welcome messages**: address and Google Maps / Waze / Apple Maps links in `get_access_info` and the events.
- No person's name is ever sent to Nuki; 190-code limit; services, diagnostics, repairs.

Requires a Nuki Web API token (scopes `smartlock`, `smartlock.auth`, `smartlock.log`).
Full documentation: [README (English)](https://github.com/XAV59213/nuki_accesxa/blob/main/README.en.md).

> Independent community project, not affiliated with Nuki Home Solutions GmbH.
