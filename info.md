# Nuki Accès XA

<img src="docs/images/logo.png" alt="Logo Nuki Accès XA" height="56">

Gestion des **codes Keypad Nuki** pour la **résidence principale** et les **logements en location**, via l'API Nuki
Web (Smart Lock Pro 5 + Keypad 2 NFC).

- **Location** : un code par séjour, créé avant l'arrivée, supprimé au départ ; arrivée réelle détectée par le journal.
- **Résidence principale** : profils d'accès récurrents (ménage, médecin, infirmière, gardien, amis, famille) avec
  jours, horaires, dates, suspension et historique des passages.
- **Famille** : un code par personne Home Assistant, passage attribué localement, notification mobile optionnelle.
- **Cartes** Lovelace : serrure et intervenants, calendrier des séjours et des créneaux, carte géographique, historique des passages.
- **Messages d'accueil** : adresse et liens Google Maps / Waze / Apple Plans dans `get_access_info` et les événements.
- Aucun nom de personne n'est envoyé à Nuki ; limite de 190 codes ; services, diagnostics, réparations.

Nécessite un jeton d'API Nuki Web (portées `smartlock`, `smartlock.auth`, `smartlock.log`).
Documentation complète : [README](https://github.com/XAV59213/nuki_accesxa#readme).

> Projet communautaire indépendant, non affilié à Nuki Home Solutions GmbH.
