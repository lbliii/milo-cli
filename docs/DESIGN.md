# Milo Design Principles

Milo is a framework with a CLI, so "design" means command definition, parsing, help, schema projection, MCP transports, scaffolding, and error reporting. Grounded in README.md, docs/architecture-guide.md, AGENTS.md, and observed behavior on 24827dd.

## Command contract

- Annotations, defaults, and constraints form one command contract; CLI parsing, direct dispatch, JSON Schema, MCP tools, and llms.txt project it differently (docs/architecture-guide.md).
- `function_to_schema()` omits Context and ctx; dispatch injects them (AGENTS.md).
- Commands can be limited to surfaces; Elbysodic uses this to keep commands on the cli and llms surfaces only.

## CLI behavior

- Usage errors (missing required option, unknown flag, unknown command) exit 2 with a usage message (observed on 24827dd).
- `-o/--output-file` refuses to overwrite an existing file unless `--force` is given (exit 1).
- `milo new` accepts lowercase letters, digits, and underscores, starting with a letter.

## MCP transports

- stdio: JSON-RPC, one request per line; diagnostics go to stderr ("MCP server ready").
- Streamable HTTP (`--mcp-http`, http extra): binds to 127.0.0.1 by default and refuses unauthenticated non-loopback binds. Modern requests carry MCP-Protocol-Version, Mcp-Method, and Mcp-Name headers matching the body. Observed rejections on 24827dd: disallowed Origin 403, wrong Content-Type 415, missing Accept 406, header mismatch 400 -32020, invalid JSON 400 -32700, body over 1 MiB 413.
- Tool errors carry structured errorData with errorCode, for example M-INP-006 and M-CMD-001.

## Verification requirement

Run the persona checks in .cursor/skills/verify-milo-cli/SKILL.md for changes to parsing, help, scaffolding, schemas, milo verify, MCP stdio or HTTP, the gateway, llms.txt, or completions.

## Open design questions

- TODO(lawrence): Confirm whether a foreign Host header without an Origin header should be rejected by the MCP HTTP transport (it returned 200 on 24827dd; the rebinding tests pair Host with Origin).
- TODO(lawrence): Confirm whether Milo error codes (M-INP-006, M-CMD-001) and JSON-RPC error codes are a stable contract for integrators.
