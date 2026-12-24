# CLI author and plugin integrator

An author defines typed commands, groups, hooks, and plugins and proves the CLI, MCP, and llms.txt projection with milo verify.

## Sub-features

- milo verify over stdio and HTTP.
- Command groups and aliases.
- Hooks, listeners, and plugins.
- MCP stdio and MCP Streamable HTTP.

## How to get to it (user POV)

1. Define commands with @cli.command.
2. Run `milo verify app.py --transport both`.
3. Connect an MCP client with --mcp or --mcp-http.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author
~~~

## Gotchas

- --mcp-http needs the http extra.
- Modern MCP HTTP requests need the MCP-Protocol-Version, Mcp-Method, and (for tools/call) Mcp-Name headers.
- milo verify exits 1 when checks fail.
