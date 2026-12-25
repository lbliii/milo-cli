---
name: verify-milo-cli-cliuser
description: Verify milo-cli from the CLI end user persona - milo new scaffolding, running commands, help, usage errors and exit codes, llms.txt, shell completions, and output files.
---

# Verify milo-cli - CLI End User Persona

A CLI end user scaffolds a project with `milo new` (README quickstart) and runs the generated CLI in a terminal or script.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py cliuser --run-id <run-id>
~~~

`milo --version` and `milo --help`; `milo new hello_milo` creates app.py, README.md, conftest.py, and tests/, and refuses to overwrite an existing project; `greet --name World` prints Hello, World! and `--loud` prints HELLO, ADA!; `--help` lists greet; a missing --name, an unknown flag, and an unknown command exit 2 with usage; `--llms-txt` lists greet; `--completions zsh` and bash emit scripts; `-o` refuses to overwrite without --force and overwrites with it; the scaffolded project's own tests pass; `milo components --json` exits 0; the fixture directory is cleaned up; CLI suites pass (scaffold, cli, help, completions, errors).

Evidence: .verify-artifacts/cliuser/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **First run:** does the README quickstart work as written for a new user?
- **Errors:** do usage errors name the missing or unknown argument and suggest --help?
- **Scripting:** are exit codes stable for success (0), command errors (1), and usage errors (2)?

See [../features/cliuser.md](../features/cliuser.md).
