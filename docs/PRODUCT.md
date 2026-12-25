# Milo Product Principles

What "good" means for milo-cli, so contributors and coding agents share the same bar. Grounded in README.md, docs/product-positioning.md, and the test suites.

## What Milo is

"One typed Python function gives people a CLI command and agents an MCP tool." (README.md). The PyPI package is milo-cli (0.5.1), "Typed Python CLIs that project one command to CLI, MCP, and llms.txt", for Python 3.14+ with one runtime dependency, kida-templates. The `milo` command scaffolds projects (`milo new`), verifies them (`milo verify`), and supports dev reload, components, and replay. Apps expose --llms-txt, --mcp (stdio), --mcp-http (Streamable HTTP, http extra), gateway registration, and completions. Chirp, Pounce, Furatena, and Elbysodic build CLIs or MCP servers on Milo.

## Core priorities (in order)

1. **One definition, three surfaces.** CLI flags, MCP input schemas, and llms.txt entries stay derived from the same typed signature.
2. **Verifiable projection.** `milo verify` catches broken imports, missing CLIs, and transport problems before a tool is registered.
3. **Correct, predictable CLI behavior.** Help, usage errors, exit codes, completions, and output files behave as documented.
4. **Safe MCP transports.** Malformed JSON-RPC, bad arguments, and hostile HTTP requests are rejected with structured errors, and MCP stdout stays JSON-RPC.
5. **Downstream compatibility.** Chirp, Pounce, Furatena, and Elbysodic keep working with Milo.

## Merge bar

- **BLOCKER:** any deterministic check in .cursor/skills/verify-milo-cli/SKILL.md fails; CLI, schema, MCP, or llms.txt regressions; downstream failures caused by the change.
- **FOLLOW-UP:** advisory critique findings and issues already present on origin/main.

## Open product questions

- TODO(lawrence): Confirm whether MCP over HTTP should accept legacy `initialize` requests without modern _meta (rejected with 400 on 24827dd) or document that HTTP clients must use the modern protocol.
- TODO(lawrence): Confirm which downstream projects and milo-cli version ranges the project commits to supporting.
