# Security reviewer

A security reviewer checks that hostile or malformed input to the scaffolder and both MCP transports is rejected or handled safely.

## Sub-features

- Scaffold project names.
- MCP stdio parse errors, argument types, unknown tools.
- MCP HTTP Origin, Host, Content-Type, Accept, protocol headers, invalid JSON, body size, bind address.

## How to get to it (user POV)

1. Expose a Milo CLI as an MCP server over stdio or HTTP.
2. Review responses for malformed requests.
3. Check that the HTTP server binds to loopback by default.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security
~~~

## Gotchas

- Missing Accept returns 406 before other checks.
- Host evil.example without an Origin header returned 200 on 24827dd; with a loopback Origin it returned 403.
- Legacy initialize over HTTP without _meta returns 400.
