## Reading this baseline

- `milo.commands` (fan-out 16) and `milo.mcp` (fan-out 13) are the coupling hubs. Next: put new dispatch behavior on the public command API instead of another private import into `commands.py`.
- `milo._errors` and `milo._types` are the wide fan-in leaves (13 and 11 components). Next: when a second caller needs a private helper, promote that name instead of adding a baseline row.
- One cycle joins `_cli_help`, `commands`, `completions`, `groups`, `llms`, and `mcp`. Next: let help and discovery read registry data without importing the MCP handler.
- Worst internal-reach files: `gateway.py` and `state.py` (24), then `mcp.py` (22) and `commands.py` (21). Next: the ratchet freezes these 185 sites; delete a row when a call moves to a public name.
- Call hubs `VerifyCheck`, `cell_width`, and `get_env` are shared helpers. Next: changes there take the existing verifier, display-cell, or template tests.
- Scanned at `ab28bfc85e14`. This branch does not change package imports; regenerate with `make graphify-baseline`.
