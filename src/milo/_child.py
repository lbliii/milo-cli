"""Backwards-compatible alias for :mod:`milo.child`.

The implementation module replaces this one in ``sys.modules`` so monkeypatches
on ``milo._child`` hit the same objects.
"""

from __future__ import annotations

import sys

import milo.child as _impl

sys.modules[__name__] = _impl
