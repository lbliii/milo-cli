<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: input

Raw input must decode to stable keys and always restore the terminal.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| raw_mode restores terminal settings when the body raises. | P0 | machine-backed | `uv run pytest tests/test_input.py -q` (`input-cleanup`) |

Guardrail: Enter raw mode only for TTYs, and keep termios calls in the platform adapter.
