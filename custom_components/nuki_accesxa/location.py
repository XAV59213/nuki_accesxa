"""Adresse, coordonnées et liens de navigation d'un logement (module pur).

Utilisé par ``get_access_info``, ``get_code`` et les événements pour permettre à une
automatisation d'envoyer un message d'accueil. Aucune adresse n'est stockée dans le dépôt :
elle vient de la configuration de l'utilisateur.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote


def _valid(lat: Any, lon: Any) -> bool:
    try:
        return -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180
    except (TypeError, ValueError):
        return False


def build_links(address: str | None, lat: float | None, lon: float | None) -> dict[str, str]:
    """Liens Google Maps, Waze et Apple Plans (coordonnées de préférence, sinon adresse)."""
    if _valid(lat, lon):
        ll = f"{float(lat):.6f},{float(lon):.6f}"  # type: ignore[arg-type]
        return {
            "google_maps": f"https://www.google.com/maps/search/?api=1&query={ll}",
            "waze": f"https://waze.com/ul?ll={ll}&navigate=yes",
            "apple_maps": f"https://maps.apple.com/?ll={ll}&q={quote(address or 'Logement')}",
        }
    if address:
        q = quote(address)
        return {
            "google_maps": f"https://www.google.com/maps/search/?api=1&query={q}",
            "waze": f"https://waze.com/ul?q={q}&navigate=yes",
            "apple_maps": f"https://maps.apple.com/?q={q}",
        }
    return {}


def location_info(address: str | None, lat: float | None, lon: float | None) -> dict[str, Any]:
    """Bloc d'emplacement exposé dans les événements et les services."""
    ok = _valid(lat, lon)
    return {
        "address": address or None,
        "latitude": float(lat) if ok else None,  # type: ignore[arg-type]
        "longitude": float(lon) if ok else None,  # type: ignore[arg-type]
        "links": build_links(address, lat, lon),
    }
