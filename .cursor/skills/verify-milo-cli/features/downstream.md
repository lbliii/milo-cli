# Downstream stack consumer

Chirp, Pounce, Furatena, and Elbysodic build CLIs or MCP servers on Milo and must keep working with this checkout.

## Sub-features

- Downstream CLI help, llms.txt, and --mcp.
- Furatena catalog MCP over stdio.
- Pounce config schema.
- Downstream contract tests in tests/.

## How to get to it (user POV)

1. Install milo-cli in a downstream project.
2. Run the downstream CLI or MCP server.
3. Upgrade milo-cli within the downstream pin range.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream --chirp <chirp> --furatena <furatena> --pounce <pounce> --elbysodic <elbysodic>
~~~

## Gotchas

- Chirp's local origin is the lbeezr/chirp fork; the helper prefers upstream/main (lbliii/chirp).
- Elbysodic lists 0 MCP tools by design (HUMAN_COMMAND_SURFACES).
- fura has no --llms-txt flag; use `fura mcp`.
