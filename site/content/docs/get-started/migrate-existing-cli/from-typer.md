---
title: "Migrate a single Typer command to Milo"
nav_title: From Typer
description: "Fix Typer’s unexpected extra argument error, then follow the same greeting through a named Milo command and an MCP tool call."
weight: 30
draft: false
lang: en
tags: [migration, typer, cli, mcp]
keywords: [typer, migration, type hints, commands]
category: onboarding
icon: terminal
---

You wrote a function called `greet`. You run `python before.py greet Ada`,
and Typer says Ada is an unexpected extra argument. Which word did it
take as the name?

## Before

Save this as `before.py` in an environment with Typer installed.

```python milo-docs:compile
import typer

app = typer.Typer()


@app.command()
def greet(name: str, loud: bool = False):
    message = f"Hello, {name}!"
    print(message.upper() if loud else message)


if __name__ == "__main__":
    app()
```

## Why Typer reports an unexpected extra argument

Run both commands against the same file.

```bash
python before.py greet Ada
python before.py Ada
```

The first prints `Got unexpected extra argument(s) (Ada)` with Typer 0.29.5.
The second prints `Hello, Ada!`. With [one command and no callback](https://typer.tiangolo.com/tutorial/commands/one-or-multiple/),
Typer runs `greet` directly. The first word after the filename fills `name`.

```text
python before.py greet Ada
                 │     └── no argument left to fill
                 └──────── name = "greet"
```

If you want callers to type `greet` today and keep typing it when you add
another command, insert this above the `if __name__` line in `before.py`.

```python milo-docs:compile
@app.callback()
def main():
    pass
```

Now `python before.py greet Ada --loud` prints `HELLO, ADA!`. If all you
needed was a stable command name in Typer, you can stop here.

Official reference for the callback pattern — [Typer callbacks](https://typer.tiangolo.com/tutorial/commands/callback/).

## After

To expose that greeting as an MCP tool too, save the following as `app.py`
with `milo-cli` installed. Give the command its public name and return the
greeting so both the terminal and a tool caller can use it.

```python milo-docs:compile
from milo import CLI

cli = CLI(name="greeter", description="Greeting commands")


@cli.command("greet", description="Return a greeting")
def greet(name: str, loud: bool = False) -> str:
    """Greet someone.

    Args:
        name: Person to greet.
        loud: If true, SHOUT.
    """
    message = f"Hello, {name}!"
    return message.upper() if loud else message


if __name__ == "__main__":
    cli.run()
```

Try the same greeting, then check what a caller can discover.

```bash
python app.py greet --name Ada --loud
python app.py --llms-txt
```

The first command prints `HELLO, ADA!`. The second lists `greet` with
`--name` required and `--loud` optional. Update any shell scripts that
pass `Ada` positionally. Keeping the Python signature alone won’t preserve
those calls.

## Check both command lines

Before changing a script that calls the greeter, run this beside `before.py`
and `app.py` with both packages installed. Use the original single-command
Typer file. If you added the callback above, set `prefix = ["greet"]`.

```python milo-docs:compile
import subprocess
import sys

prefix = []
def run(*args):
    return subprocess.check_output([sys.executable, *args], text=True).strip()

for flags, expected in [([], "Hello, Ada!"), (["--loud"], "HELLO, ADA!")]:
    assert run("before.py", *prefix, "Ada", *flags) == expected
    assert run("app.py", "greet", "--name", "Ada", *flags) == expected
```

A silent run means both greetings agree in both modes. If Typer rejects
`Ada`, [check which word it consumed](https://lbliii.github.io/milo-cli/docs/get-started/migrate-existing-cli/from-typer/#why-typer-reports-an-unexpected-extra-argument). If the terminal works
and a tool call fails, continue to the agent contract below. For a failure
after the tool reaches your service, [trace the web request](https://lbliii.github.io/lbliii/python-web-troubleshooting/).

[Preview the greeting’s MCP input schema](https://lbliii.github.io/lbliii/cli-to-mcp-schema/). Remove the default from `loud` and check the required fields. Run the download to see the schema Milo generates from the original command and docstring.

## Mapping

| Typer concept | Milo equivalent |
|---|---|
| `typer.run(main)` | `cli = CLI(...); @cli.command(...); cli.run()` |
| `app = typer.Typer()` | `cli = CLI(...)` |
| `@app.command()` | `@cli.command("name", description="...")` |
| Required argument from `name: str` | Required `--name` option and schema field |
| Option from `flag: bool = False` | Optional flag from `flag: bool = False` |
| Function docstring help | Function docstring plus `Args:` parameter descriptions |

## Add the agent contract

Run `milo verify app.py` to check that discovery lists `greet` and that
the MCP transport works. To check the greeting itself, save this next to
`app.py` as `test_greet.py` and run `python -m pytest test_greet.py` with
pytest installed.

```python milo-docs:compile
from app import cli
from milo.mcp import _call_tool


def test_mcp_dispatch():
    result = _call_tool(cli, {"name": "greet", "arguments": {"name": "Ada", "loud": True}})
    assert result["content"][0]["text"] == "HELLO, ADA!"
```

## What To Watch

- Replace output-first handlers with return values when agents need structured
  data.
- Document every public parameter. `milo verify` warns when schema fields lack
  descriptions.
- Keep interactive behavior behind `ctx.is_interactive` so MCP calls remain
  deterministic.
