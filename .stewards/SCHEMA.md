# Steward manifest schema

`.stewards/manifest.toml` is the source of truth for generated `AGENTS.md` maps.
`project.py` renders them. `verify.py --coverage` checks the graph, the proof
files, code-domain coverage, the 24 KiB active-map budget, and the line caps
(root 40, nested 15).

Top-level fields: `network`, `intro`, `commands`, `gotchas`, `max_active_bytes`,
`coverage_roots`.

`[check.<id>]` has `invoke`, `location`, and optional `proof_contains`. The
location file must exist and contain that text.

`[[steward]]` owns one map (`id`, `path`) and may set `point_of_view` and
`guardrails`. The nested renderer shows the first guardrail only.

`[[invariant]]` is `machine` (with `enforced_by`), `manual` (with an evidence
file and anchor), or `none`. Use `machine` only when a test, lint, or hook
actually runs the command.
