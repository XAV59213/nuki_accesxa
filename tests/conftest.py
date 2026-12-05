"""Charge les modules purs du paquet sans exécuter __init__.py (qui importe Home Assistant)."""

import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG_DIR = ROOT / "custom_components" / "nuki_location"

for name, path in (("custom_components", ROOT / "custom_components"), ("custom_components.nuki_location", PKG_DIR)):
    mod = types.ModuleType(name)
    mod.__path__ = [str(path)]
    sys.modules[name] = mod
