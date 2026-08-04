---
title: Milo
description: One typed Python function becomes a CLI command, MCP tool, and llms.txt entry
template: home.html
weight: 100
type: page
draft: false
lang: en
keywords: [milo, python cli, mcp tools, agent tools, json schema, llms.txt, terminal apps]
category: home
cascade:
  author: lbliii

blob_background: true

cta_buttons:
  - text: Get Started
    url: /docs/get-started/
    style: primary
  - text: Compare Approaches
    url: /docs/about/comparisons/
    style: secondary

show_recent_posts: false
---

## One Function. Three Surfaces.

**Build Python capabilities that stay truthful for humans and agents.**

Define a command once with annotations, constraints, defaults, and a docstring.
Milo derives the human CLI, direct Python dispatch, MCP JSON Schema and tool,
and llms.txt discovery from that shared contract—then verifies the assembled
application before you register it with an agent.

![Milo, a Russian blue cat, routing one typed command into terminal, MCP, and agent-discovery surfaces](https://raw.githubusercontent.com/lbliii/milo-cli/main/site/assets/images/milo-command-switchyard-hero.webp)

```python
from milo import CLI

cli = CLI(name="greet", description="Say hello", version="1.0")


@cli.command("greet", description="Return a greeting")
def greet(name: str, loud: bool = False) -> str:
    """Greet someone by name."""
    message = f"Hello, {name}!"
    return message.upper() if loud else message


if __name__ == "__main__":
    cli.run()
```

---

## One Command Contract

:::{cards}
:columns: 2
:gap: medium

:::{card} Human CLI
:icon: terminal
Milo derives argparse commands, options, defaults, help, and terminal
presentation from the registered function.
:::{/card}

:::{card} MCP Tool
:icon: cpu
The same signature becomes enforced JSON Schema, tool metadata, structured
dispatch, progress, errors, and results.
:::{/card}

:::{card} Agent Discovery
:icon: search
llms.txt and MCP `tools/list` stay tied to the command definition instead of a
separate hand-maintained catalog.
:::{/card}

:::{card} Verification
:icon: check-circle
`milo verify app.py` checks import, schema, discovery, MCP Apps, gateway
projection, and real subprocess JSON-RPC transport.
:::{/card}

:::{/cards}

## Humans and Agents Need Different Presentation

The operation stays shared; the boundary adapts. A human can receive a
confirmation, form, multi-screen flow, or live terminal view. An agent receives
structured input and output without an interactive prompt blocking the call.

Milo's terminal runtime adds immutable state, pure reducers, Kida templates,
commands, sagas, and deterministic test helpers when a command needs a richer
human interface.

[Build a typed command](./docs/build-clis/commands/) or
[build an interactive app](./docs/build-apps/).

---

## Know the Boundary

Choose Milo when drift between a human CLI and its agent-facing tool is the
problem you want the framework to own. Choose Typer when only the polished human
CLI matters. Choose FastMCP when remote MCP transport, auth, clients, deployment,
and protocol breadth are the product.

[Read the evidence-backed comparison](./docs/about/comparisons/).

---

## Pure Python, Explicit Proof

- Python 3.14+ with required free-threaded CI lanes.
- One runtime dependency: `kida-templates`.
- Standard annotations and docstrings remain the schema source.
- Public claims are classified in the repository's `public-claims.json` ledger.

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

Python-native. Free-threading ready. No npm required.
