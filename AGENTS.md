<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Milo

Use this map plus the nearest scoped map. Manifest: `.stewards/manifest.toml`.

## Commands

- `make preflight` — ruff, format, templates, import boundaries, internal-import ratchet, ty.
- `make test` — pytest with `PYTHON_GIL=0`.
- `make docs-test` — strict templates and tagged snippets.
- `uv run python .stewards/project.py --check` and `uv run python .stewards/verify.py --coverage`.

## Gotchas

- Runtime dependency is only `kida-templates`. No click, rich, Pydantic, attrs, or C extensions.
- `function_to_schema()` omits `Context` and `ctx`; dispatch injects them. Reducers stay pure.
- MCP stdout is JSON-RPC. Library code returns values; diagnostics use stderr or `errorData`.
- Public names in `src/milo/__init__.py` stay lazy via `__getattr__`. Keep `_Py_mod_gil()`.
- Shared state in `state.py`, `app.py`, `gateway.py`, `_child.py`, and registries needs a lock and a `PYTHON_GIL=0` test.
- Restore raw mode, alternate screen, cursor, mouse, and resize monitors even when render or teardown fails.
- `.kida` templates compile strict with `validate_calls=True`. `{% def %}` stays top-level.

## Maps

| Steward | Map | Invariants | Automated backing |
| --- | --- | --- | --- |
| benchmarks | `benchmarks/AGENTS.md` | 1 | 0% |
| core | `src/milo/AGENTS.md` | 1 | 100% |
| docs | `docs/AGENTS.md` | 1 | 100% |
| examples | `examples/AGENTS.md` | 1 | 100% |
| input | `src/milo/input/AGENTS.md` | 1 | 100% |
| root | `AGENTS.md` | 5 | 100% |
| scaffold | `src/milo/_scaffold/AGENTS.md` | 1 | 100% |
| site | `site/AGENTS.md` | 1 | 100% |
| templates | `src/milo/templates/AGENTS.md` | 1 | 100% |
| testing | `src/milo/testing/AGENTS.md` | 1 | 100% |
| tests | `tests/AGENTS.md` | 1 | 100% |

Audit only: [.stewards/PROTOCOL.md](.stewards/PROTOCOL.md).
