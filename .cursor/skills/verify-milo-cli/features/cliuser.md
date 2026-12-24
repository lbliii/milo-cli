# CLI end user

A CLI end user scaffolds a project with milo new and runs the generated CLI.

## Sub-features

- milo new and project name validation.
- Command execution, help, and usage errors.
- llms.txt and shell completions.
- Output files (-o, --force).

## How to get to it (user POV)

1. Run `milo new hello_milo`.
2. Run `python hello_milo/app.py greet --name World`.
3. Use --help, --llms-txt, or --completions.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py cliuser
~~~

## Gotchas

- Global flags such as -o go before the subcommand.
- -o refuses to overwrite an existing file without --force (exit 1).
