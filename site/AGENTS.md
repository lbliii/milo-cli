<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: site

The public site is the contract readers see after the README.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| Public-claim evidence paths exist. | P1 | machine-backed | `uv run pytest tests/docs/test_public_claims.py -q` (`public-claims`) |

Guardrail: Release notes, CHANGELOG.md, and pyproject.toml version metadata tell the same story.
