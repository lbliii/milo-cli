<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: scaffold

`milo new` and `milo verify` are the first path agents and humans copy.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| A freshly scaffolded project passes milo verify. | P0 | machine-backed | `uv run pytest tests/test_verify.py -q` (`scaffold-verify`) |

Guardrail: Refuse to overwrite an existing directory, and do not add a runtime dependency to the default project.
