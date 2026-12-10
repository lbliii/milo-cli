<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: templates

Bundled Kida templates stay strict and readable without color.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| Bundled and example .kida files compile with validate_calls. | P0 | machine-backed | `uv run python scripts/check_templates.py` (`templates`) |

Guardrail: Keep `{% def %}` at top level, and measure terminal width with display cells rather than `len()`.
