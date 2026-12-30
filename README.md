# [![Milo — Python CLI and MCP tools](https://raw.githubusercontent.com/lbliii/milo-cli/main/site/brand/assets/readme.webp)](https://lbliii.github.io/milo-cli/)

[![PyPI version](https://img.shields.io/pypi/v/milo-cli.svg)](https://pypi.org/project/milo-cli/)
[![Build Status](https://github.com/lbliii/milo-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/lbliii/milo-cli/actions/workflows/ci.yml)
[![Python 3.14+](https://img.shields.io/badge/python-3.14+-blue.svg)](https://pypi.org/project/milo-cli/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

**One typed Python function gives people a CLI command and agents an MCP tool.**

Milo builds command-line flags, an MCP input schema and an `llms.txt`
entry from the same Python signature. Add a `loud: bool = False` option
and Milo adds a CLI flag and a boolean field in the tool schema. Change the
default in one place.

[Furatena’s catalog](https://github.com/lbliii/furatena/blob/main/src/furatena/catalog/mcp.py)
uses Milo to expose documentation search and retrieval to MCP clients.

[Try the console](https://lbliii.github.io/milo-cli/) · [Quickstart](https://lbliii.github.io/milo-cli/docs/get-started/) · [Compare Typer and FastMCP](https://lbliii.github.io/milo-cli/docs/about/comparisons/)

[Verify a Python command as an MCP tool](https://lbliii.github.io/milo-cli/docs/build-clis/mcp/)

## Run a command and verify its MCP tool

With [uv](https://docs.astral.sh/uv/) installed, run these commands in an
empty directory. They create a working project, call its greeting command
and verify both transports.

```bash milo-docs:skip reason=downloads-package-and-creates-project
uvx --python 3.14 --from milo-cli milo new hello_milo
uv run --python 3.14 --with milo-cli python hello_milo/app.py greet --name World
uv run --python 3.14 --with milo-cli milo verify hello_milo/app.py --transport both
```

The command prints `Hello, World!`. The verifier checks the generated schema
and discovery metadata, starts a subprocess for a real JSON-RPC handshake and
exercises the ASGI HTTP transport. Do not register a new tool until it reports zero failures.

<details>
<summary>Connect the verified project to Claude Code over stdio</summary>

```bash milo-docs:skip reason=requires-claude-cli-and-user-registration
claude mcp add --transport stdio hello_milo -- \
  uv run --python 3.14 --with milo-cli python "$PWD/hello_milo/app.py" --mcp
```

</details>

## What is Milo?

Milo is a Python 3.14+ framework for building a CLI and an MCP server together.
Here’s the core of the [greeting example](examples/greet). Save it as
`app.py` and install `milo-cli` with `python -m pip install milo-cli`.

```python milo-docs:compile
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

Try all three outputs from this file.

| Command | Result |
| --- | --- |
| `python app.py greet --name Ada --loud` | Prints `HELLO, ADA!` in the terminal. |
| `python app.py --llms-txt` | Lists the command for discovery. |
| `python app.py --mcp` | Waits for a client to call tools over standard input and output. |

## When to choose Milo

Use Milo when the same operation needs a terminal interface and a structured
tool. A deployment command, for instance, can ask a person for confirmation
while exposing progress and structured results to an agent. See the
[deploy example](examples/deploy).

If you only need a CLI, start with Typer. If you need a standalone MCP server
with its own hosting and authentication, look at FastMCP. When you need both
interfaces to agree, [compare the same command in each approach](https://lbliii.github.io/milo-cli/docs/about/comparisons/).

- **Existing CLI.** The [mature-CLI adoption guide](https://lbliii.github.io/milo-cli/docs/get-started/migrate-existing-cli/framework-adoption/) covers how to migrate one command at a time.
- **Web service.** Mount `cli.asgi_app()` in an ASGI host or install the optional `milo-cli[http]` adapter.
- **Terminal app.** Use [Kida views and reducers](https://lbliii.github.io/milo-cli/docs/build-apps/) for forms, wizards and multi-screen workflows.

Getting [Typer’s “unexpected extra argument”](https://lbliii.github.io/milo-cli/docs/get-started/migrate-existing-cli/from-typer/#why-typer-reports-an-unexpected-extra-argument)?
[Check both command lines](https://lbliii.github.io/milo-cli/docs/get-started/migrate-existing-cli/from-typer/#check-both-command-lines) before updating scripts that call your CLI.
If a command reaches your service but returns the wrong page, [trace the request](https://lbliii.github.io/lbliii/python-web-troubleshooting/).

[Preview a command’s MCP input schema](https://lbliii.github.io/lbliii/cli-to-mcp-schema/) · [Download the Python example](https://lbliii.github.io/lbliii/assets/labs/milo-cli.zip)

## Examples

Start with [`examples/greet`](examples/greet), then use the
[examples/README.md](examples/README.md) map for run commands and copy paths.

| Example | What it demonstrates |
|---|---|
| [greet](examples/greet) | Smallest CLI + MCP + llms.txt definition |
| [deploy](examples/deploy) | Deploy with progress and confirmation from the CLI or MCP |
| [mcp_app](examples/mcp_app) | MCP Apps UI resource with structured fallback |
| [ctxdemo](examples/ctxdemo) | Context injection, output, progress, and confirmation |
| [groups](examples/groups) | Nested command groups |
| [lazyapp](examples/lazyapp) | Deferred imports for fast startup |
| [devtool](examples/devtool) | Production CLI with `before_command`/`after_command`, completions, and doctor |
| [taskman](examples/taskman) | `@cli.command`, `@cli.resource`, llms.txt, and MCP |
| [outputgallery](examples/outputgallery) | Terminal reports and diagnostics |
| [configapp](examples/configapp) | TOML configuration and profiles |
| [pluggable](examples/pluggable) | Hooks, listeners, and plugins |
| [buildpipe](examples/buildpipe) | Dependency-aware pipelines and retries |
| [counter](examples/counter) | Smallest reducer-driven terminal app |
| [todo](examples/todo) | Modal input and derived filtering |
| [stopwatch](examples/stopwatch) | Tick-driven animation |
| [filepicker](examples/filepicker) | Viewports and saga I/O |
| [wizard](examples/wizard) | Forms and multi-screen flows |
| [fetcher](examples/fetcher) | Generator-based side effects |
| [downloader](examples/downloader) | Parallel work, delays, and timeouts |
| [spinner](examples/spinner) | Bubbletea-style `Cmd` thunks |
| [liverender](examples/liverender) | Live rendering outside an `App` |

For a recording-ready demonstration of hooks, CLI, MCP, TUI, and MCP Apps in
one scenario, run the [Waypoint showcase](showcase/waypoint/).

## Project notes

Milo is pre-1.0. The [release notes](https://lbliii.github.io/milo-cli/releases/)
cover upgrades. The following links point to the checks behind each claim.

- CLI + MCP + llms.txt from one definition ([evidence: one-definition-three-surfaces](./public-claims.json))
- Transport and schema verification ([evidence: verify-ten-check-conformance](./public-claims.json))
- Free-threading ready, tested on Python 3.14t with `PYTHON_GIL=0` ([evidence: free-threaded-runtime](./public-claims.json))
- One runtime dependency, `kida-templates` ([evidence: one-runtime-dependency](./public-claims.json))

[Agent quickstart](docs/agent-quickstart.md) · [Testing](docs/testing.md) · [Architecture](docs/architecture-guide.md) · [API reference](https://lbliii.github.io/milo-cli/docs/reference/)

## Development

```bash
git clone https://github.com/lbliii/milo-cli.git
cd milo-cli
uv sync --group dev --python 3.14t
make ci
make docs-test
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for repository setup, proof, changelog,
and pull-request expectations. Report vulnerabilities through
[SECURITY.md](SECURITY.md), not a public issue.

## Preview the documentation theme

Run `./studio.sh` with uv to build a temporary Pages site and open Plume
Studio. Pass a staged Pages directory to reuse an export. Click an element
to trace its styles, then use **Compare live** to try edits across the home
page and reader at phone or desktop widths. Review can patch local
presentation CSS. Generated theme files stay preview-only.
Stop with Ctrl-C.

## License

MIT License.
