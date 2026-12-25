# verify-milo-cli feature map

Maintained verification source for milo-cli, organized by persona. Each persona has a deterministic pass/fail check (scripts/verify/persona_checks.py <persona>) and an advisory critique rubric that never blocks on its own.

## Isolation and safety

- The MCP HTTP server binds only to 127.0.0.1 on a free port from 8775, 8776, and 8786. Never use port 8140.
- Stop only servers started by the helper, by their recorded PID. Never kill by process name.
- Store proof artifacts in .verify-artifacts/<persona>/<run-id>/ (gitignored).
- Downstream runs use detached temporary worktrees; never modify the Chirp, Furatena, Pounce, or Elbysodic checkouts.
- Never run --mcp-install or --mcp-uninstall.

## Driving conventions

- Run with PYTHON_GIL=0 so free-threading behavior is exercised.
- Drive the real milo and app CLIs, and send real JSON-RPC over pipes and HTTP.
- Temporary fixture directories are removed by the helper.

## Proof and skip reporting

- Record persona, commit SHA, command, and artifact path with every proof.
- Report skipped or unproven surfaces explicitly, including downstream checks skipped without their checkout option.

## Feature entry contract

Each persona feature file starts with an H1 title and one-paragraph summary, followed by exactly four H2 sections: Sub-features, How to get to it (user POV), Driving it with persona_checks.py, Gotchas.

## Personas

- [CLI end user](./cliuser.md) - scaffold, run commands, help, exit codes, llms.txt, completions, output files.
- [CLI author and plugin integrator](./author.md) - milo verify, groups, hooks and plugins, MCP stdio, MCP HTTP.
- [Security reviewer](./security.md) - scaffold names, MCP stdio errors, MCP HTTP transport checks.
- [Downstream stack consumer](./downstream.md) - Chirp, Pounce, Furatena, Elbysodic with this checkout installed.
