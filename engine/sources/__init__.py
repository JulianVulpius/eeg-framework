from __future__ import annotations

import importlib
import inspect
import pkgutil

from .base import BiomarkerSource, SourceError, StreamSpec  # noqa: F401

REGISTRY: dict[str, type[BiomarkerSource]] = {}
LOAD_ERRORS: dict[str, str] = {}


def load_sources() -> dict[str, type[BiomarkerSource]]:
    REGISTRY.clear()
    LOAD_ERRORS.clear()
    for module_info in pkgutil.iter_modules(__path__):
        name = module_info.name
        if name.startswith("_") or name in ("base", "manager"):
            continue
        try:
            module = importlib.import_module(f"{__name__}.{name}")
        except Exception as exc:
            LOAD_ERRORS[name] = f"{type(exc).__name__}: {exc}"
            continue
        for _attr, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, BiomarkerSource) and obj.kind and obj.__module__ == module.__name__:
                if obj.kind in REGISTRY:
                    LOAD_ERRORS[name] = f"kind '{obj.kind}' is used twice"
                    continue
                REGISTRY[obj.kind] = obj
    return REGISTRY


load_sources()
