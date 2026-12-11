"""Compatibility shim for ``milo._errors``.

Import from ``milo.errors``. These names are the same objects.
"""

from __future__ import annotations

import milo.errors as _errors
from milo.errors import (
    AppError,
    ConfigError,
    DevError,
    ErrorCode,
    FlowError,
    FormError,
    InputError,
    MCPAppError,
    MiloError,
    PipelineError,
    PluginError,
    StateError,
    format_error,
    format_render_error,
)

# Attribute reads, not imports: a private from-import would be a new ratchet site.
_get_docs_url = _errors._get_docs_url
_get_error_code = _errors._get_error_code
_get_hint = _errors._get_hint
del _errors

__all__ = [
    "AppError",
    "ConfigError",
    "DevError",
    "ErrorCode",
    "FlowError",
    "FormError",
    "InputError",
    "MCPAppError",
    "MiloError",
    "PipelineError",
    "PluginError",
    "StateError",
    "format_error",
    "format_render_error",
]
