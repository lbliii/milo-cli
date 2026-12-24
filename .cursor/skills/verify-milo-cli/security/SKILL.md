---
name: verify-milo-cli-security
description: Verify milo-cli from the security reviewer persona - scaffold project name validation, MCP stdio parse and argument errors, and MCP Streamable HTTP Origin, Host, content type, Accept, protocol header, invalid JSON, and body size checks.
---

# Verify milo-cli - Security Reviewer Persona

A security reviewer sends hostile or malformed input to the scaffolder and to both MCP transports and checks that Milo rejects or safely handles it.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security --run-id <run-id>
~~~

`milo new` rejects ../escape, a/b, an absolute path, .., .hidden, and Upper, and creates nothing outside the target; MCP stdio returns -32700 for invalid JSON, M-INP-006 for a wrong argument type, an error for an unknown tool, returns markup as plain text, keeps serving afterwards, and writes only JSON-RPC to stdout; the MCP HTTP server on 127.0.0.1:8776 rejects a disallowed Origin (403), Origin null, a non-loopback Host paired with a loopback Origin (403), a wrong Content-Type (415), missing Accept (406), a protocol version mismatch (400), a mismatched Mcp-Name (400), invalid JSON (400 -32700), and a body over 1 MiB (413), allows a same-origin loopback Origin, still serves valid requests afterwards, and listens only on 127.0.0.1; the server stops and the fixture directory is cleaned up; security suites pass.

Evidence: .verify-artifacts/security/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **Rebinding:** is a foreign Host without an Origin header meant to be accepted? It returned 200 on 24827dd.
- **Legacy clients:** is rejecting legacy initialize over HTTP the intended HTTP contract?
- **Defaults:** are the 1 MiB body limit and loopback-only bind documented for integrators who mount cli.asgi_app()?

See [../features/security.md](../features/security.md).
