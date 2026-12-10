"""Backwards-compatible shim. Implementation lives in :mod:`milo.cli_help`."""

from __future__ import annotations

import milo.cli_help as _impl

generate_help_all = _impl.generate_help_all
_format_cmd_markdown = _impl._format_cmd_markdown
_format_group_markdown = _impl._format_group_markdown

__all__ = ["_format_cmd_markdown", "_format_group_markdown", "generate_help_all"]
