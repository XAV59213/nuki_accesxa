# Leaflet 1.9.4 (bibliothèque tierce, embarquée)

Ce dossier contient **sans modification** la version 1.9.4 de [Leaflet](https://leafletjs.com) (licence BSD 2-Clause,
voir `LICENSE`), publiée sur npm (`leaflet@1.9.4`, dossier `dist/`). Elle est servie par Home Assistant depuis le chemin
statique de l'intégration (`/nuki_accesxa_static/leaflet/…`) : aucun CDN, la carte fonctionne sans accès à un
hébergeur de bibliothèques (seules les tuiles OpenStreetMap viennent d'Internet).

| Fichier | SHA-256 (base64, identique à l'archive npm) |
|---|---|
| `leaflet.js` | `20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=` |
| `leaflet.css` | `p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=` |

`images/` : icônes référencées par `leaflet.css` (marqueurs, bouton de couches).
Pour mettre à jour : remplacer ces fichiers par ceux de la nouvelle version, mettre à jour `LEAFLET_VERSION` dans
`nuki-accesxa-map-lib.js` et les sommes ci-dessus (un test vérifie la cohérence).
