---
name: verify-milo-cli-author
description: Verify milo-cli from the CLI author and plugin integrator persona - milo verify over stdio and HTTP, command groups and aliases, hooks and plugins, MCP stdio, and MCP Streamable HTTP.
---

# Verify milo-cli - CLI Author and Plugin Integrator Persona

An author defines typed commands, groups, hooks, and plugins once and relies on Milo to project them to the CLI, MCP tools, and llms.txt, then proves the projection with `milo verify`.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author --run-id <run-id>
~~~

`milo verify --transport both` passes on the scaffold, examples/groups, and showcase/waypoint, and `milo verify` passes on examples/pluggable; `milo verify` exits 1 for a module without a CLI and for a missing target; groups and aliases (repo, r, repo settings, repo cfg, issue) work; the pluggable example runs plugin hooks and lists them; MCP stdio initialize, tools/list (greet with required name), and tools/call (HELLO, MCP!); the MCP HTTP server starts on 127.0.0.1:8775, answers server/discover, tools/list, and tools/call (HELLO, HTTP!), then stops and releases the port; the fixture directory is cleaned up; author suites pass.

Evidence: .verify-artifacts/author/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **One definition:** do help, schema, MCP tool, and llms.txt agree after a signature change?
- **Verify output:** does `milo verify` explain each failure with a repair hint?
- **HTTP setup:** is the http extra requirement and the modern header contract easy to discover?

See [../features/author.md](../features/author.md).
