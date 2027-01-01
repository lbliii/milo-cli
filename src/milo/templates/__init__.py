"""Built-in templates and template environment factory."""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Any

_TEMPLATE_DIR = Path(__file__).parent
_default_env: Any = None
_default_env_lock = Lock()


def get_env(
    *,
    theme: dict | None = None,
    enable_capture: bool = False,
    **kwargs: Any,
) -> Any:
    """Create a kida Environment with the built-in template loader.

    Returns a kida Environment with a chained loader:
    user templates -> milo built-in templates -> kida components.

    Args:
        theme: Optional dict of ``{name: ThemeStyle}`` overrides.
            When *autoescape* is ``"terminal"`` (the default), a ``style``
            filter and ``theme`` global are registered automatically.
            Pass a custom dict to override the default palette.
        enable_capture: Forward to kida as ``enable_capture``. When ``True``,
            renders made under :func:`kida.captured_render` populate a
            :class:`~kida.RenderCapture` exposing per-block output, content
            keys, and changed-from data — the building blocks for
            :class:`~kida.FreezeCache` / :class:`~kida.RenderManifest` static
            site flows. Off by default to keep compile cost identical to
            kida's own default.
        **kwargs: Forwarded to ``kida.Environment``.
    """
    global _default_env

    # Return cached singleton when called with default args
    is_default = theme is None and not enable_capture and not kwargs
    if is_default:
        if _default_env is not None:
            return _default_env
        with _default_env_lock:
            if _default_env is not None:
                return _default_env
            _default_env = _build_env(theme=theme, enable_capture=enable_capture, **kwargs)
            return _default_env
    return _build_env(theme=theme, enable_capture=enable_capture, **kwargs)


def _build_env(
    *,
    theme: dict | None = None,
    enable_capture: bool = False,
    **kwargs: Any,
) -> Any:
    from kida import Environment, FileSystemLoader

    loaders = []

    # User-provided loader
    if "loader" in kwargs:
        user_loader = kwargs.pop("loader")
        if user_loader is not None:
            loaders.append(user_loader)

    # Built-in milo templates
    loaders.append(FileSystemLoader(str(_TEMPLATE_DIR)))

    if len(loaders) == 1:
        loader = loaders[0]
    else:
        from kida import ChoiceLoader

        loader = ChoiceLoader(loaders)

    kwargs.setdefault("autoescape", "terminal")
    kwargs.setdefault("inline_components", True)
    kwargs.setdefault("validate_calls", True)
    kwargs["enable_capture"] = enable_capture
    env = Environment(loader=loader, **kwargs)

    # Register theme system when in terminal mode
    if kwargs.get("autoescape", "terminal") == "terminal":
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
        )
        from milo.theme import DEFAULT_THEME, ThemeProxy, make_style_filter

        resolved_theme = theme if theme is not None else DEFAULT_THEME

        # Use kida's terminal_color capability flag
        color = env.terminal_color is True

        env.globals["theme"] = ThemeProxy(resolved_theme, color=color)
        env._filters["style"] = make_style_filter(resolved_theme, color=color)
        env._filters["cell_width"] = cell_width
        env._filters["cell_pad"] = cell_ljust
        env._filters["cell_rpad"] = cell_rjust
        env._filters["cell_truncate"] = cell_truncate
        env._filters["cell_fit"] = cell_fit
        env._filters["cell_fill"] = cell_fill
        env._filters["cell_meter"] = cell_meter
        env._filters["rule_line"] = rule_line
        env._filters["divider_line"] = divider_line
        env._filters["bottom_rule"] = bottom_rule
        env._filters["frame_line"] = frame_line
        env._filters["max_cell_width"] = max_cell_width
        env._filters["rail_line"] = rail_line
        env._filters["open_rule"] = open_rule
        env._filters["open_rule_divider"] = open_rule_divider
        env._filters["open_rule_end"] = open_rule_end

    return env
