"""Backward-compatible shim for :mod:`milo.cells`.

Import display-cell helpers from :mod:`milo.cells`. Names on this module are
the same objects.
"""

from __future__ import annotations

import milo.cells as _cells
from milo.cells import (
    bottom_rule,
    cell_fill,
    cell_fit,
    cell_ljust,
    cell_meter,
    cell_rjust,
    cell_truncate,
    cell_width,
    divider_line,
    frame_line,
    max_cell_width,
    open_rule,
    open_rule_divider,
    open_rule_end,
    rail_line,
    rule_line,
    strip_ansi,
)

_ANSI_RE = _cells._ANSI_RE
_rule_tail = _cells._rule_tail
del _cells

__all__ = [
    "bottom_rule",
    "cell_fill",
    "cell_fit",
    "cell_ljust",
    "cell_meter",
    "cell_rjust",
    "cell_truncate",
    "cell_width",
    "divider_line",
    "frame_line",
    "max_cell_width",
    "open_rule",
    "open_rule_divider",
    "open_rule_end",
    "rail_line",
    "rule_line",
    "strip_ansi",
]
