"""Banc de test Home Assistant complet (pytest-homeassistant-custom-component).

Lancement : ``pip install -r requirements_test_ha.txt && python -m pytest tests_ha`` (voir CONTRIBUTING.md).
Le dossier ``tests/`` contient les tests purs (sans Home Assistant) ; celui-ci démarre un vrai ``hass``.
Aucun appel réseau : ``NukiApi._request`` est remplacé par un faux serveur Nuki en mémoire, sans jeton réel.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")
pytest_plugins = ["pytest_homeassistant_custom_component"]

LOCK_ID = 1111111111
FAKE_TOKEN = "fake-test-token"


def smartlock() -> dict[str, Any]:
    """Une Smart Lock Pro avec Keypad 2 (données fictives)."""
    return {
        "smartlockId": LOCK_ID, "name": "Porte test", "type": 4, "authId": 1, "firmwareVersion": "5.0.0",
        "config": {"name": "Porte test", "keypad2Paired": True},
        "state": {"state": 1, "batteryCritical": False, "batteryCharge": 90, "doorState": 2, "keypad2BatteryCritical": False},
    }


class FakeNuki:
    """Faux serveur : répond par chemin, enregistre les écritures (aucune ne doit avoir lieu sans séjour)."""

    def __init__(self) -> None:
        self.writes: list[tuple[str, str]] = []
        self.auths: list[dict[str, Any]] = []

    async def request(self, method: str, path: str, *args: Any, **kwargs: Any) -> Any:
        if method != "GET":
            self.writes.append((method, path))
            return None
        if path == "/smartlock":
            return [smartlock()]
        if path.startswith(f"/smartlock/{LOCK_ID}/auth"):
            return list(self.auths)
        if path.startswith(f"/smartlock/{LOCK_ID}/log"):
            return []
        if path.startswith(f"/smartlock/{LOCK_ID}"):
            return smartlock()
        if path.startswith("/account"):
            return []
        return [] if path.endswith("s") else {}


@pytest.fixture
def fake_nuki():
    server = FakeNuki()
    with patch("custom_components.nuki_accesxa.api.NukiApi._request", new=server.request):
        yield server


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield
