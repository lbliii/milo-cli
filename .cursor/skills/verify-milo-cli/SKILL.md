---
name: verify-milo-cli
description: End-to-end verification of milo-cli (Milo, typed Python CLIs that project one command to CLI, MCP, and llms.txt) across four personas - CLI end user, CLI author and plugin integrator, security reviewer, and downstream stack consumer (Chirp, Pounce, Furatena, Elbysodic). Use before merging changes to command parsing, help, scaffolding, schema generation, milo verify, MCP stdio, MCP Streamable HTTP, the gateway, llms.txt, or completions.
---

# Verify milo-cli

Project-local verification skill for milo-cli, organized by persona. Each persona has two layers:

1. **Deterministic pass/fail checks:** real `milo new`, `milo verify`, scaffolded app, example, and showcase runs; MCP stdio JSON-RPC over pipes; the scaffold's MCP Streamable HTTP server on 127.0.0.1; downstream CLIs run from temporary worktrees with this checkout installed; and the repo's own pytest suites. All driven by one helper script.
2. **Advisory critique rubric:** what that persona would find confusing, slow, unsafe, or broken. Reported as commentary, never a silent merge blocker.

The personas come from the README, docs/product-positioning.md, and the downstream pins: end users run `milo new` and the generated CLI; authors and integrators define typed commands, groups, hooks, and plugins and prove them with `milo verify`; security reviewers care about MCP input validation, HTTP transport checks, and scaffold paths; and Chirp, Pounce, Furatena, and Elbysodic depend on milo-cli (pyproject files in ~/Developer, checked 2026-12-24).

## Persona skills (nested)

- **CLI end user (scaffold, run commands, help, exit codes, llms.txt, completions, output files):** [cliuser/SKILL.md](cliuser/SKILL.md)
- **CLI author and plugin integrator (milo verify, groups, hooks and plugins, MCP stdio, MCP HTTP):** [author/SKILL.md](author/SKILL.md)
- **Security reviewer (scaffold names, MCP stdio errors, MCP HTTP Origin, Host, headers, body size):** [security/SKILL.md](security/SKILL.md)
- **Downstream stack consumer (Chirp, Pounce, Furatena, Elbysodic with this checkout installed):** [downstream/SKILL.md](downstream/SKILL.md)

Feature map index: [features/README.md](features/README.md).

## Merge bar

- **BLOCKER (holds merge):** any deterministic check fails; CLI output, exit codes, schemas, or MCP error codes change unexpectedly; MCP HTTP transport checks stop rejecting bad requests; downstream (Chirp, Pounce, Furatena, Elbysodic) failures caused by the change.
- **FOLLOW-UP (do not hold merge):** advisory critique findings, and failures already present on origin/main. Compare downstream failures with the same checks run against the published milo-cli before blaming the branch.

## Launch

- **Environment:** Python 3.14t. In a fresh worktree run `uv sync --group dev --extra http --python 3.14t` (the http extra installs uvicorn, which `--mcp-http` needs). The helper sets PYTHON_GIL=0 and PYTHONPATH=src for every subprocess.
- **Ports:** the MCP HTTP server binds only to 127.0.0.1 on a free port from 8775, 8776, and 8786. Never use port 8140 (Lawrence's live preview). Never kill a process you did not start; the helper stops only the PIDs it started.
- **Fixtures:** `milo new` scaffolds and broken apps are written into temporary directories created by the helper.

## Doctor

~~~sh
PYTHON_GIL=0 PYTHONPATH=src uv run --no-sync python -c "import sys, milo; print(milo.__file__, sys._is_gil_enabled())"   # this checkout's src/milo, False
.venv/bin/milo --version
.venv/bin/python -c "import uvicorn; print(uvicorn.__version__)"   # needed for --mcp-http
git rev-parse --short HEAD
lsof -nP -iTCP:8775 -iTCP:8776 -iTCP:8786 -sTCP:LISTEN   # should be empty before a run
~~~

## Drive

~~~sh
make verify-personas CHIRP=/Users/lbeezr/Developer/chirp FURATENA=/Users/lbeezr/Developer/furatena POUNCE=/Users/lbeezr/Developer/pounce ELBYSODIC=/Users/lbeezr/Developer/elbysodic
# or one persona:
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py cliuser
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream --chirp <chirp checkout> --furatena <furatena checkout> --pounce <pounce checkout> --elbysodic <elbysodic checkout>
~~~

Exit code 0 means every deterministic check passed. Then apply the persona's critique rubric to the evidence.

## Evidence

- .verify-artifacts/<persona>/<run-id>/ (gitignored): report.md, report.json, milo verify output, MCP HTTP server logs, and pytest logs.
- Proof standards: drive the real milo and app CLIs, send real JSON-RPC over pipes and HTTP, capture exit codes, status codes, and responses, check cleanup (server exited, port released, temporary directories and worktrees removed), and keep evidence after cleanup.

## Cleanup

- The helper stops each MCP HTTP server it started with SIGTERM to its recorded PID, waits, and checks the port is released. Temporary fixture directories and downstream worktrees are removed in finally blocks (git worktree remove --force on the temporary path only, then prune) and asserted gone. Evidence stays.
- Never kill by process name. Never modify the Chirp, Furatena, Pounce, or Elbysodic checkouts. Never run `--mcp-install` or `--mcp-uninstall`, which change the user's gateway registration.

## Helpers

- scripts/verify/persona_checks.py - executable; --help lists personas and options. --run-id names the evidence directory; --out overrides it.

## Gotchas

- `--mcp-http` fails with "Standalone MCP HTTP requires the optional HTTP extra" unless the http extra is installed.
- Modern MCP HTTP requests need Content-Type application/json, Accept listing application/json and text/event-stream, MCP-Protocol-Version matching the body _meta, Mcp-Method, and Mcp-Name for tools/call. Missing Accept returns 406 before other checks run.
- A legacy `initialize` over HTTP without _meta returns 400 -32602 "Modern MCP request metadata is missing: _meta" on 24827dd; stdio accepts legacy initialize (protocolVersion 2025-11-25).
- `milo new` project names must be lowercase letters, digits, and underscores and start with a letter.
- Global flags such as -o/--output-file and --force go before the subcommand.
- Elbysodic origin/main limits its commands to the cli and llms surfaces (HUMAN_COMMAND_SURFACES), so `elbysodic --mcp` answers tools/list with 0 tools by design.
- `milo components --json` prints a Kida MigrationWarning (K-WARN-002) on stderr.

## Maintenance loop

Run /maintain-verification-skill periodically to keep the feature map aligned with new milo subcommands, MCP protocol versions, and downstream consumers.
