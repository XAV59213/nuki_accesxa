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
- La carte géographique charge Leaflet depuis `unpkg.com` (somme de contrôle SRI vérifiée) et les tuiles depuis
  OpenStreetMap, uniquement lorsqu'une carte est affichée dans votre navigateur.

## Versions prises en charge
Seule la dernière version (branche `main`) reçoit des correctifs.
