"""Backwards-compatible alias for :mod:`milo.compat`.

The implementation module replaces this one in ``sys.modules`` so monkeypatches
and module globals on ``milo._compat`` hit the same objects.
"""

from __future__ import annotations

import sys

import milo.compat as _impl

sys.modules[__name__] = _impl
