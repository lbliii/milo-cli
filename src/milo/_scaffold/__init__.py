"""Backwards-compatible shim. Implementation lives in :mod:`milo.scaffold`."""

from __future__ import annotations

import milo.scaffold as _impl

ScaffoldError = _impl.ScaffoldError
scaffold = _impl.scaffold
_TEMPLATE_DIR = _impl._TEMPLATE_DIR
_NAME_RE = _impl._NAME_RE

__all__ = ["_NAME_RE", "_TEMPLATE_DIR", "ScaffoldError", "scaffold"]
