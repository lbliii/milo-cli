# ᗣᗣ Milo

[![PyPI version](https://img.shields.io/pypi/v/milo-cli.svg)](https://pypi.org/project/milo-cli/)
[![Build Status](https://github.com/lbliii/milo-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/lbliii/milo-cli/actions/workflows/ci.yml)
[![Python 3.14+](https://img.shields.io/badge/python-3.14+-blue.svg)](https://pypi.org/project/milo-cli/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

![Milo, a Russian blue cat, routing one typed command into terminal, MCP, and agent-discovery surfaces](site/assets/images/milo-command-switchyard-hero.webp)

**One typed Python function becomes a human CLI command, an MCP tool, and an
agent-readable discovery entry.**
([evidence: one-definition-three-surfaces](./public-claims.json))

Milo keeps the interfaces for people, Python, and AI agents tied to one command
contract. Define the types, defaults, constraints, and docstring once; Milo
derives argparse, JSON Schema, MCP dispatch, and llms.txt without a second
adapter layer.

[Get started](https://lbliii.github.io/milo-cli/docs/get-started/) ·
[Read the docs](https://lbliii.github.io/milo-cli/docs/) ·
[Compare with Typer + FastMCP](https://lbliii.github.io/milo-cli/docs/about/comparisons/)

## Prove It in 60 Seconds

With [`uv`](https://docs.astral.sh/uv/) installed, paste this into a clean
directory. `uv` downloads Python 3.14 and Milo when needed:

```bash milo-docs:skip reason=downloads-package-and-creates-project
uvx --python 3.14 --from milo-cli milo new hello_milo
uv run --python 3.14 --with milo-cli python hello_milo/app.py greet --name World
uv run --python 3.14 --with milo-cli milo verify hello_milo/app.py --transport both
```

The command prints `Hello, World!`. The verifier
([evidence: verify-ten-check-conformance](./public-claims.json)) exercises
import, schema generation, MCP discovery, MCP Apps conformance, gateway
projection, a real subprocess JSON-RPC handshake, and, with `--transport both`,
the dependency-free ASGI HTTP transport. Do not register a new tool until it
reports zero failures.

Give Claude Code the same file as a local stdio MCP server:

```bash milo-docs:skip reason=requires-claude-cli-and-user-registration
claude mcp add --transport stdio hello_milo -- \
  uv run --python 3.14 --with milo-cli python "$PWD/hello_milo/app.py" --mcp
```

Now the terminal and the agent call the same function.

## What is Milo?

Milo is a pure-Python framework for capabilities that must stay aligned across
human and agent interfaces. One command definition owns **CLI + MCP + llms.txt**,
including parsing, generated schema, validation, discovery, dispatch, and
structured results.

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

That definition becomes:

| Surface | Milo derives |
|---|---|
| Human CLI | argparse command, help, flags, exit behavior, and terminal rendering |
| Python | direct typed dispatch through `invoke()`, `call()`, and `call_raw()` |
| MCP | truthful `inputSchema`, validation, tool metadata, and JSON-RPC dispatch |
| Discovery | llms.txt and MCP `tools/list` from the same registered command |

## Why Milo

- **One contract, not synchronized wrappers.** A renamed option or tighter
  constraint cannot quietly update the CLI while leaving the MCP tool behind.
- **Verification is part of the product.** `milo verify app.py` checks the
  assembled application, not just an isolated schema. `--transport both` also
  proves the dependency-free ASGI HTTP transport.
- **Stdio and embeddable HTTP.** The same command contract runs locally with
  `--mcp`, inside an ASGI host through `cli.asgi_app()`, or through the
  optional `milo-cli[http]` adapter. Uvicorn stays out of the base install.
- **Humans and agents get appropriate presentation.** A person can receive a
  confirmation flow or terminal UI while an agent receives structured input,
  progress, errors, and results.
- **Types stay auditable.** Standard annotations, `Annotated[...]` constraints,
  defaults, and docstrings are the schema source—without another model layer.
- **Terminal applications are first-class.** Immutable state, pure reducers,
  Kida views, forms, flows, commands, and sagas support interactive tools when a
  single command needs a richer human experience.
- **Free-threading ready.** Milo is tested with `PYTHON_GIL=0` on Python 3.14t.
  ([evidence: free-threaded-runtime](./public-claims.json))
- **One runtime dependency.** Milo depends only on `kida-templates`; there is no
  Click, Rich, Pydantic, curses, or compiled runtime layer.
  ([evidence: one-runtime-dependency](./public-claims.json))

## Use Milo For

- Internal or developer CLIs that agents should discover and call safely.
- Dual-mode commands: interactive for people, structured over MCP for agents.
- Tool gateways that collect several local CLIs behind one agent connection.
- Wizards, installers, forms, and multi-screen terminal workflows.
- Commands that stream progress or expose resources and MCP Apps UI metadata.
- Refactorable command suites that need schema, direct-dispatch, and protocol
  parity tests.

If MCP itself is the product—including hosted transports, clients, auth, and
deployment—start with FastMCP. If only the polished human CLI matters, Typer may
be the stronger fit. Choose Milo when drift between the human and agent
surfaces is the problem you want the framework to own.

Migrating an established framework or developer CLI? The
[mature-CLI adoption guide](https://lbliii.github.io/milo-cli/docs/get-started/migrate-existing-cli/framework-adoption/)
covers compatibility inventory, phased cutover, and exact-version downstream
proof.

## Interactive Terminal Apps

Milo also supplies an Elm-style runtime for commands that need more than line
output:

```python milo-docs:compile
from milo import Action, App


def reducer(state, action: Action):
    if state is None:
        return {"count": 0}
    if action.type == "INCREMENT":
        return {"count": state["count"] + 1}
    return state


app = App(template="counter.kida", reducer=reducer, initial_state=None)
```

State remains explicit, reducers remain pure, effects move through `Cmd` or
sagas, and Kida templates own presentation. See
[Build Apps](https://lbliii.github.io/milo-cli/docs/build-apps/) for forms,
flows, input, live rendering, cleanup, and testing.

## Examples

Start with [`examples/greet`](examples/greet), then use the
[examples/README.md](examples/README.md) map for run commands and copy paths.

| Example | What it demonstrates |
|---|---|
| [greet](examples/greet) | Smallest CLI + MCP + llms.txt definition |
| [deploy](examples/deploy) | Flagship dual-mode command with progress and confirmation |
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

## Explore

- [Agent quickstart](docs/agent-quickstart.md): from typed function to verified
  Claude MCP tool.
- [Testing guide](docs/testing.md): schema, direct dispatch, MCP dispatch,
  verifier, rendering, and free-threading proof.
- [Build CLIs](https://lbliii.github.io/milo-cli/docs/build-clis/): commands,
  groups, context, output, MCP, gateway, help, and llms.txt.
- [Build Apps](https://lbliii.github.io/milo-cli/docs/build-apps/): state,
  reducers, templates, forms, flows, effects, input, and live rendering.
- [Quality](https://lbliii.github.io/milo-cli/docs/quality/): verification,
  testing, debugging, and pipelines.
- [Reference](https://lbliii.github.io/milo-cli/docs/reference/): schema,
  dispatch, error codes, actions, and public types.

## Status

Milo is pre-1.0. The core commitment is stable: one typed definition owns its
human CLI, Python dispatch, MCP tool, and agent discovery contract. Public
claims are classified in [`public-claims.json`](public-claims.json); pending
claims stay out of product copy until their evidence lands.

See the [release notes](https://lbliii.github.io/milo-cli/releases/) for current
changes and migration guidance.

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

## Python Components Ecosystem

Milo is the terminal and agent-tooling layer in a personal, pure-Python stack
built for Python 3.14t.

| | Project | Role |
|--:|---|---|
| **⌁⌁** | [Chirp](https://github.com/lbliii/chirp) | Web framework |
| **=^..^=** | [Pounce](https://github.com/lbliii/pounce) | ASGI server |
| **)彡** | [Kida](https://github.com/lbliii/kida) | Server-side component system |
| **∿∿** | [Purr](https://github.com/lbliii/purr) | Content runtime |
| **ᓚᘏᗢ** | [Bengal](https://github.com/lbliii/bengal) | Static-site integration |
| **ฅᨐฅ** | [Patitas](https://github.com/lbliii/patitas) | Markdown parser |
| **⌾⌾⌾** | [Rosettes](https://github.com/lbliii/rosettes) | Syntax highlighter |
| **ᗣᗣ** | **Milo** | CLI and agent-tooling framework ← You are here |

## License

MIT License — see [LICENSE](LICENSE).
