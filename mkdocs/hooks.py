from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pygments
import pygments.lexers
from pygments.lexers import _mapping

_LEXER_DIR = Path(__file__).resolve().parent.parent / "pygments"


def _load_lexer(name: str, class_name: str):
    spec = importlib.util.spec_from_file_location(f"nml_site_kit_{name}", _LEXER_DIR / f"{name}_lexer.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name} lexer")
    module = importlib.util.module_from_spec(spec)
    # Pygments' _load_lexers() imports the module by name after clearing the
    # lexer cache, so register it in sys.modules and expose the class via __all__.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.__all__ = [class_name]
    return getattr(module, class_name)


def on_config(config, **kwargs):
    added = {}
    for name, class_name in (("nml", "NmlLexer"), ("ebnf", "EbnfLexer")):
        cls = _load_lexer(name, class_name)
        key = f"{class_name}NmlSiteKit"
        added[key] = (cls.__module__, cls.name, tuple(cls.aliases), tuple(cls.filenames), ())
    # Keep the kit entries first so `ebnf` overrides Pygments' builtin lexer.
    merged = dict(added)
    merged.update(_mapping.LEXERS)
    _mapping.LEXERS.clear()
    _mapping.LEXERS.update(merged)
    pygments.lexers._lexer_cache.clear()
    # Pygments does not re-export get_lexer_by_name at package level; downstream
    # verification uses `from pygments import get_lexer_by_name`.
    if not hasattr(pygments, "get_lexer_by_name"):
        pygments.get_lexer_by_name = pygments.lexers.get_lexer_by_name
    return config
