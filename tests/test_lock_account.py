"""Tests unitaires : _maybe_account tolère un jeton sans scope account."""

from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import sys
import types
from unittest.mock import AsyncMock

import pytest

from custom_components.nuki_accesxa.api import (
    NukiApiAuthError,
    NukiApiConnectionError,
    NukiApiForbiddenError,
)


def _load_lock_coordinator_module():
    """Import lock_coordinator with lightweight Home Assistant stubs when HA is absent."""
    try:
        from custom_components.nuki_accesxa import lock_coordinator  # type: ignore[import-not-found]
        return lock_coordinator
    except ImportError:
        pass

    stubs: dict[str, types.ModuleType] = {}

    def _pkg(name: str) -> types.ModuleType:
        mod = types.ModuleType(name)
        mod.__path__ = []  # type: ignore[attr-defined]
        stubs[name] = mod
        return mod

    _pkg("homeassistant")
    ce = _pkg("homeassistant.config_entries")
    ce.ConfigEntry = type("ConfigEntry", (), {})  # type: ignore[attr-defined]
    core = _pkg("homeassistant.core")
    core.HomeAssistant = type("HomeAssistant", (), {})  # type: ignore[attr-defined]
    exc = _pkg("homeassistant.exceptions")
    exc.ConfigEntryAuthFailed = type("ConfigEntryAuthFailed", (Exception,), {})  # type: ignore[attr-defined]
    _pkg("homeassistant.helpers")
    dr = _pkg("homeassistant.helpers.device_registry")
    dr.async_get = lambda hass: None  # type: ignore[attr-defined]
    dr.async_entries_for_config_entry = lambda reg, eid: []  # type: ignore[attr-defined]
    uc = _pkg("homeassistant.helpers.update_coordinator")

    class _BaseCoordinator:
        def __class_getitem__(cls, _item):
            return cls

    uc.DataUpdateCoordinator = _BaseCoordinator  # type: ignore[attr-defined]
    uc.UpdateFailed = type("UpdateFailed", (Exception,), {})  # type: ignore[attr-defined]
    _pkg("homeassistant.util")
    dt_mod = _pkg("homeassistant.util.dt")
    dt_mod.utcnow = lambda: datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)  # type: ignore[attr-defined]

    # Stub HA-only sibling modules imported at module top level by lock_coordinator.
    pkg_prefix = "custom_components.nuki_accesxa"
    for sibling in ("battery_ha", "entries_ha", "coordinator"):
        full = f"{pkg_prefix}.{sibling}"
        if full not in sys.modules:
            m = types.ModuleType(full)
            if sibling == "coordinator":
                m.NukiLocationCoordinator = type("NukiLocationCoordinator", (), {})  # type: ignore[attr-defined]
            stubs[full] = m

    saved = {k: sys.modules.get(k) for k in stubs}
    sys.modules.update(stubs)
    try:
        mod_path = Path(__file__).resolve().parents[1] / "custom_components" / "nuki_accesxa" / "lock_coordinator.py"
        spec = importlib.util.spec_from_file_location(f"{pkg_prefix}._lock_coordinator_test", mod_path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.modules.pop(spec.name, None)
        return mod
    finally:
        for k, prev in saved.items():
            if prev is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = prev


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [NukiApiAuthError(401, "Not authorized"), NukiApiForbiddenError(403, "Forbidden")])
async def test_maybe_account_ignores_auth_errors_and_caches_timestamp(error: Exception) -> None:
    mod = _load_lock_coordinator_module()
    coord = mod.NukiLockCoordinator.__new__(mod.NukiLockCoordinator)
    coord.api = types.SimpleNamespace(async_get_account=AsyncMock(side_effect=error))
    coord.account = {"type": 1}
    coord._account_at = None

    await coord._maybe_account()

    assert coord.account == {}
    assert coord._account_at is not None
    assert coord.api.async_get_account.await_count == 1

    # Second call within ACCOUNT_REFRESH window must not hit GET /account again.
    await coord._maybe_account()
    assert coord.api.async_get_account.await_count == 1


@pytest.mark.asyncio
async def test_maybe_account_still_propagates_non_auth_errors() -> None:
    mod = _load_lock_coordinator_module()
    coord = mod.NukiLockCoordinator.__new__(mod.NukiLockCoordinator)
    coord.api = types.SimpleNamespace(
        async_get_account=AsyncMock(side_effect=NukiApiConnectionError(None, "timeout"))
    )
    coord.account = {}
    coord._account_at = None

    with pytest.raises(NukiApiConnectionError):
        await coord._maybe_account()
    assert coord._account_at is None
