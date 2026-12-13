"""Import shim for the hyphen-named sync-site-kit script.

Python import statements cannot target ``sync-site-kit.py`` directly because
hyphens are not valid in module names. Tests and consumers therefore import
``sync_site_kit``, which loads the canonical CLI module from disk and
re-exports its public functions.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_MODULE_PATH = Path(__file__).with_name("sync-site-kit.py")
_spec = importlib.util.spec_from_file_location("sync_site_kit_impl", _MODULE_PATH)
if _spec is None or _spec.loader is None:
    raise ImportError(f"cannot load site-kit sync module from {_MODULE_PATH}")

_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

source_sha = _module.source_sha
sync = _module.sync
main = _module.main

__all__ = ["source_sha", "sync", "main"]
