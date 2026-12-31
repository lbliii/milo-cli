---
name: milo-cli-clis
description: Build and verify typed Python CLIs with milo-cli so one function is a terminal command, an MCP tool, and an llms.txt entry. Use when scaffolding a CLI, adding commands or groups, exposing tools to agents, or checking schema and transport with milo verify.
---

# milo-cli

PyPI package: `milo-cli`. Import: `milo`. Console script: `milo`. Requires Python 3.14+.

One typed function is the contract. Type hints become CLI flags, the MCP `inputSchema`, and the `--llms-txt` catalog. Parameters without defaults are required. `Args:` docstring lines become parameter descriptions.

## Install

```bash
python -m pip install milo-cli
# or: uv pip install milo-cli
milo --version
```

Standalone MCP HTTP (`--mcp-http`) needs the optional extra: `pip install 'milo-cli[http]'`. Mounting `cli.asgi_app()` does not.

## Core workflow

Scaffold, run, inspect discovery, then verify before registering an MCP host:

```bash
milo new hello_milo
python hello_milo/app.py greet --name World
python hello_milo/app.py --llms-txt
python hello_milo/app.py --mcp
milo verify hello_milo/app.py --transport both
```

`milo new` names must match `^[a-z][a-z0-9_]*$`. The command refuses to overwrite an existing directory.

Author a command:

```python
from milo import CLI

cli = CLI(name="greet", description="Say hello", version="1.0")

@cli.command("greet", description="Return a greeting")
def greet(name: str, loud: bool = False) -> str:
    """Greet someone by name.

    Args:
        name: The person to greet.
        loud: If true, SHOUT.
    """
    message = f"Hello, {name}!"
    return message.upper() if loud else message

if __name__ == "__main__":
    cli.run()
```

`python app.py greet --name Ada --loud` prints `HELLO, ADA!`. Underscores in parameter names become hyphenated flags (`dry_run` → `--dry-run`). Boolean defaults become switches.

Call the same handler from Python:

```python
cli.call("greet", name="Ada", loud=True)          # "HELLO, ADA!"
cli.invoke(["greet", "--name", "Ada"])            # InvokeResult
```

`cli.call()` and `cli.call_raw()` take the Python parameter names, not CLI flags. Grouped commands use a dotted path: `cli.call("repo.list", limit=2)`.

## Examples

### 1. Scaffold and verify both transports

```bash
milo new my_cli
python my_cli/app.py greet --name Alice --loud
# HELLO, ALICE!
milo verify my_cli/app.py --transport both
```

Default `milo verify` runs 10 stdio checks. `--transport both` adds `mcp_http_transport` and `mcp_apps_http_transport`. Warnings do not fail the process; failures exit 1.

### 2. Nested groups

```python
from milo import CLI

cli = CLI(name="ghub", description="Mini GitHub CLI", version="0.1.0")
repo = cli.group("repo", description="Repository operations", aliases=("r",))

@repo.command("list", description="List repositories", aliases=("ls",))
def repo_list(owner: str = "octocat", limit: int = 10) -> list[dict]:
    """List repositories for an owner."""
    return [{"name": f"{owner}/project-1", "stars": 42}][:limit]

if __name__ == "__main__":
    cli.run()
```

```bash
python app.py repo list --limit 2 --format json
python app.py r ls --owner octocat
```

`--format` accepts `plain`, `json`, or `table`.

### 3. Context, constraints, and MCP-only surfaces

```python
from typing import Annotated
from milo import CLI, Context, MaxLen, MinLen, MiloError, ErrorCode

cli = CLI(name="deployer", description="Deploy a service", version="0.2.0")

@cli.command("deploy", description="Deploy a service", annotations={"destructiveHint": True})
def deploy(
    environment: Annotated[str, MinLen(1)],
    service: Annotated[str, MaxLen(64)],
    ctx: Context,
) -> dict[str, str]:
    """Deploy a service.

    Args:
        environment: Target environment.
        service: Service name.
    """
    ctx.info(f"Deploying {service} to {environment}")
    if environment not in {"staging", "production"}:
        raise MiloError(
            ErrorCode.INP_ARGUMENT_CONSTRAINT,
            "unknown environment",
            argument="environment",
            constraint={"enum": ["staging", "production"]},
        )
    return {"environment": environment, "service": service}

@cli.command("serve", surfaces=("cli",))
def serve() -> None:
    """Run a long-lived local server."""
```

`ctx` and `Context` parameters are injected and omitted from CLI flags and MCP schemas. `surfaces=("cli",)` keeps a command off MCP and llms.txt. `hidden=True` hides it everywhere.

## Pitfalls

- Do not `print()` from a handler that MCP will call. Stdout is JSON-RPC. Use `ctx.info`, `ctx.error`, `ctx.log`, or return a value.
- Return `str`, numbers, `bool`, `None`, `dict`, `list`, or a dataclass. Other types fail JSON encoding.
- Document every parameter in `Args:` or `Annotated[..., Description("...")]`. `milo verify` warns when a schema field has no description.
- Put global flags before the subcommand: `-o` / `--output-file`, `--force`, `-v`, `-q`, `--format` is per-command.
- `--mcp-http` binds `127.0.0.1:8000` by default. A non-loopback `--host` is refused unless you pass `--allow-unauthenticated` or mount authenticated `cli.asgi_app()`.
- `python app.py --mcp` waits on stdin. Register it as a stdio MCP server; do not treat a silent process as a hang without a client.
- `cli.group(...).command` has no `annotations=` argument. Put MCP hints on `@cli.command`.
- Lazy commands (`cli.lazy_command(name, import_path, schema=...)`) need a precomputed schema, including `"default"` on optional properties, or startup imports the handler.

## Docs

- Home: https://lbliii.github.io/milo-cli/
- Install: https://lbliii.github.io/milo-cli/docs/get-started/installation/
- Quickstart: https://lbliii.github.io/milo-cli/docs/get-started/quickstart/
- Commands: https://lbliii.github.io/milo-cli/docs/build-clis/commands/
- MCP: https://lbliii.github.io/milo-cli/docs/build-clis/mcp/
- Schema: https://lbliii.github.io/milo-cli/docs/reference/schema/
- API reference: https://lbliii.github.io/milo-cli/docs/reference/
- Agent quickstart (repo): `docs/agent-quickstart.md`

See [reference.md](reference.md) for signatures and flags.
