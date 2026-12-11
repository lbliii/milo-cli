# Milo Product Positioning

This brief keeps Milo's README, package metadata, documentation site, launch
copy, and visual system centered on one evidence-backed product story. It is a
messaging guide, not a public API contract.

## Category

Milo is a **CLI and agent-tooling framework for Python**.

"Terminal UI framework" describes an important capability but misses Milo's
strongest distinction. "MCP framework" overstates the protocol surface. Lead
with the problem Milo owns: one capability must stay truthful across human CLI,
Python, MCP, and agent discovery.

## Audience

Lead for Python developers who:

- maintain internal, developer, or operational CLIs that agents should call;
- want CLI parsing and MCP schema to share one source of truth;
- need structured results for agents without sacrificing human presentation;
- build interactive terminal workflows, forms, or multi-screen tools; or
- care about auditable types and free-threaded Python 3.14t.

## Problem

Teams commonly build an MCP server beside an existing CLI. The two surfaces
start aligned, then drift as one adds defaults, constraints, renamed options,
hidden commands, or richer errors. The adapter still runs, but it is no longer
true.

## Promise

> One typed Python function becomes a human CLI command, an MCP tool, and an
> agent-readable discovery entry.

The short supporting line is:

> Define the command once. Milo derives and verifies CLI + MCP + llms.txt.

## Message Pillars

### 1. One definition owns every surface

Types, defaults, `Annotated[...]` constraints, and docstrings feed argparse,
direct Python dispatch, JSON Schema, MCP tools, and llms.txt.

**Proof:** the `one-definition-three-surfaces` entry in
`public-claims.json` names the command and protocol tests behind the claim.

### 2. Verification makes the projection trustworthy

Generating a schema is not enough. `milo verify app.py` checks the assembled
application from import through subprocess JSON-RPC transport.

**Proof:** `src/milo/verify.py` defines the ten checks and
`tests/test_verify.py` exercises success and repair paths.

### 3. Humans and agents receive appropriate presentation

The operation stays shared while its boundary adapts. Humans can receive
terminal rendering, confirmation, forms, or flows; agents receive structured
input, progress, errors, and results.

**Proof:** command, Context, MCP, and terminal-runtime examples exercise both
paths without duplicating the business function.

### 4. Pure Python with an explicit runtime

Milo uses standard Python types, one runtime dependency (`kida-templates`), and
a concurrency model tested with the GIL disabled on Python 3.14t.

**Proof:** package metadata, CI, stress tests, and the claims ledger bound each
statement.

## Boundaries

- Milo does not replace every CLI framework or every MCP platform.
- Typer may be stronger when only the human CLI matters.
- FastMCP may be stronger when hosted MCP transports, clients, auth, deployment,
  and protocol breadth are the product.
- Milo's current public MCP promise is local stdio. Streamable HTTP and parallel
  HTTP tool-call claims remain pending until their evidence lands.
- Terminal applications are a first-class pillar, not the opening category.
- Milo is pre-1.0; stable commitments should not be described as a frozen API.

## Message Hierarchy

Use this order on landing surfaces:

1. One typed function becomes CLI, MCP, and agent discovery.
2. Shared schema and dispatch prevent cross-surface drift.
3. `milo verify` proves the assembled contract.
4. Dual-mode human and agent presentation.
5. Interactive terminal runtime for richer workflows.
6. One dependency and free-threading as engineering proof.
7. Gateway, MCP Apps, sagas, pipelines, and advanced runtime features.

## Preferred Terms

| Prefer | Avoid as the lead | Reason |
|---|---|---|
| one command contract | AI-native magic | Concrete and testable |
| CLI + MCP + llms.txt | every protocol | Names the proven surfaces |
| generated and enforced JSON Schema | automatic types | States what Milo actually owns |
| verified before registration | production ready | Bounded by the ten-check verifier |
| one runtime dependency | lightweight | Stronger metadata-backed proof |
| free-threading tested | no-GIL speed | Avoids an unproven performance claim |

## Reusable Descriptions

**One sentence**

Milo turns one typed Python function into a human CLI command, an MCP tool, and
an llms.txt discovery entry, then verifies that the surfaces agree.

**Short paragraph**

Milo is a pure-Python CLI and agent-tooling framework. Define a command once
with annotations and a docstring; Milo derives argparse, direct Python dispatch,
MCP JSON Schema, validation, and llms.txt. Use the same runtime for structured
agent tools and reducer-driven terminal applications.

## Hero Direction

The hero depicts Milo as an active Russian blue cat operating a three-way
command switchboard. One paw feeds a single definition tile into the mechanism,
the other throws the routing lever, and his tail closes a signal path. Three
tracks terminate in terminal, MCP-tool, and discovery artifacts.

The visual belongs to the same personal-project family as Kida and Murlocs:
tactile screen-print texture, limited inks, confident shapes, and a character
who causes the system to work. Russian blue, slate, green, copper, and parchment
give Milo a distinct terminal-at-night identity.

## Editorial Standard

Prefer short sentences, concrete nouns, and proof near each claim. Cut feature
inventories that do not help a reader decide, repeated explanations, inflated
category language, and implementation detail before the promise is clear. The
README should orient and persuade; the published docs should teach; internal
agent docs should remain executable; the claims ledger should authorize public
proof.
