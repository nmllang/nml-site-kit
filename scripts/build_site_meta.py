"""Import shim for the hyphen-named build-site-meta script.

Python import statements cannot target ``build-site-meta.py`` directly because
hyphens are not valid in module names. Tests and consumers therefore import
``build_site_meta``, which loads the canonical CLI module from disk and
re-exports its public functions.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_MODULE_PATH = Path(__file__).with_name("build-site-meta.py")
_spec = importlib.util.spec_from_file_location("build_site_meta_impl", _MODULE_PATH)
if _spec is None or _spec.loader is None:
    raise ImportError(f"cannot load site meta builder from {_MODULE_PATH}")

_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

build_meta = _module.build_meta
parse_meta = _module.parse_meta
pages = _module.pages

__all__ = ["build_meta", "parse_meta"]
