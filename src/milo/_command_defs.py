"""Backward-compatible shim for :mod:`milo.command_defs`.

Import command records from :mod:`milo.command_defs`. Names on this module,
including ``_make_command_def`` and ``_is_context_param``, are the same objects.
"""

from __future__ import annotations

import milo.command_defs as _defs
from milo.command_defs import (
    CommandDef,
    CommandSurface,
    GlobalOption,
    InvokeResult,
    LazyCommandDef,
    LazyImportError,
    PromptDef,
    ResourceDef,
    RootOptionSpec,
    is_context_param,
    make_command_def,
)

_VALID_COMMAND_SURFACES = _defs._VALID_COMMAND_SURFACES
_normalize_surfaces = _defs._normalize_surfaces
_is_context_param = is_context_param
_make_command_def = make_command_def
del _defs

__all__ = [
    "CommandDef",
    "CommandSurface",
    "GlobalOption",
    "InvokeResult",
    "LazyCommandDef",
    "LazyImportError",
    "PromptDef",
    "ResourceDef",
    "RootOptionSpec",
    "is_context_param",
    "make_command_def",
]
