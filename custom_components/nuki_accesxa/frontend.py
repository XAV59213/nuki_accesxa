"""Publication et enregistrement automatique des deux cartes Lovelace."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import CARD_FILES, CARD_URL_BASE, INTEGRATION_VERSION


async def async_register_cards(hass: HomeAssistant) -> None:
    """Sert ``frontend/*.js`` et les charge dans chaque session (version = cache-busting)."""
    if getattr(hass, "http", None) is None:
        return
    folder = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL_BASE, str(folder), False)])
    for name in CARD_FILES:
        add_extra_js_url(hass, f"{CARD_URL_BASE}/{name}?v={INTEGRATION_VERSION}")
