**🇫🇷 Français** · [🇬🇧 English](#security-policy)

# Politique de sécurité

## Signaler une vulnérabilité
Ne publiez **pas** de faille dans un ticket public. Utilisez le signalement privé de GitHub
(**Security → Report a vulnerability** sur [XAV59213/nuki_accesxa](https://github.com/XAV59213/nuki_accesxa/security/advisories/new)).
Vous recevrez un accusé de réception dès que possible.

## Données sensibles manipulées
| Donnée | Où elle vit | Garde-fous |
|---|---|---|
| Jeton d'API Nuki Web | `entry.data` de Home Assistant | champ mot de passe, jamais journalisé, masqué dans les diagnostics |
| Code Keypad (PIN) | Store Home Assistant (`.storage`, clair comme les autres secrets HA) | jamais en attribut, journal ni événement ; lu à la demande par un administrateur (`get_code`, WebSocket réservé aux administrateurs) |
| URL iCal | options de l'entrée | traitées comme des secrets, masquées dans les diagnostics |
| Adresse, coordonnées, libellés de profils, personnes liées | options de l'entrée | masqués dans les diagnostics ; jamais envoyés à Nuki |

- Les noms des codes envoyés à Nuki (`NA-<TYPE>-<8 hex>`) ne contiennent aucune donnée personnelle.
- Les services d'écriture et de lecture de codes sont réservés aux administrateurs Home Assistant.
- Principe de moindre privilège : l'entité `lock` et le service `lock_action` exigent la portée `smartlock.action`,
  facultative et désactivée par défaut.
- Protégez vos sauvegardes Home Assistant : elles contiennent le jeton et les codes en clair.
- Leaflet (BSD 2-Clause) est **embarqué** dans l'intégration (dossier `frontend/leaflet/`, sans CDN, aucun code tiers téléchargé) ; la carte
  géographique charge seulement les tuiles depuis OpenStreetMap, uniquement lorsqu'une carte est affichée dans votre navigateur.

## Versions prises en charge
Seule la dernière version (branche `main`) reçoit des correctifs.

---

## Security policy

**🇬🇧 English** · [🇫🇷 Français](#politique-de-sécurité)

### Reporting a vulnerability
Do **not** disclose a vulnerability in a public issue. Use GitHub's private reporting
(**Security → Report a vulnerability** on [XAV59213/nuki_accesxa](https://github.com/XAV59213/nuki_accesxa/security/advisories/new)).
You will receive an acknowledgement as soon as possible.

### Sensitive data handled
| Data | Where it lives | Safeguards |
|---|---|---|
| Nuki Web API token | Home Assistant `entry.data` | password field, never logged, masked in diagnostics |
| Keypad code (PIN) | Home Assistant Store (`.storage`, plain text like other HA secrets) | never in an attribute, log or event; read on demand by an administrator (`get_code`, WebSocket restricted to administrators) |
| iCal URL | entry options | treated as secrets, masked in diagnostics |
| Address, coordinates, profile labels, linked people | entry options | masked in diagnostics; never sent to Nuki |

- The names of the codes sent to Nuki (`NA-<TYPE>-<8 hex>`) contain no personal data.
- Services that write or read codes are restricted to Home Assistant administrators.
- Least privilege: the `lock` entity and the `lock_action` service require the `smartlock.action` scope, which is optional
  and disabled by default.
- Protect your Home Assistant backups: they contain the token and the codes in clear text.
- Leaflet (BSD 2-Clause) is **bundled** with the integration (`frontend/leaflet/` folder, no CDN, no third-party code downloaded); the map
  card only loads tiles from OpenStreetMap, only when a map is displayed in your browser.

### Supported versions
Only the latest version (`main` branch) receives fixes.
