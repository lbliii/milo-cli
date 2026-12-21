---
title: "Get started with the Milo Python CLI framework"
draft: false
weight: 20
lang: en
type: doc
description: "Install Milo, create a new command or find a migration path for a CLI you already maintain."
keywords: [get started, installation, quickstart]
tags: [onboarding]
icon: rocket
nav_title: "Get Started"
---

Install Milo with `pip install milo-cli` (requires Python 3.14+), then scaffold
a typed command that works as a human CLI, MCP tool, and llms.txt entry.

:::{cards}
:columns: 1-2
:gap: medium

:::{card} Installation
:icon: download
:link: ./installation/
:description: Install with uv, pip, or from source
:badge: Step 1
Set up Milo and verify your Python 3.14t environment.
:::{/card}

:::{card} Quickstart
:icon: rocket
:link: ./quickstart/
:description: Build a typed CLI/MCP command in 5 minutes
:badge: Step 2
Scaffold a command, run it, inspect schemas, test it, and verify MCP transport.
:::{/card}

:::{card} Migrate Existing CLI
:icon: workflow
:link: ./migrate-existing-cli/
:description: Translate argparse, Click, Typer, Fire, or Cobra patterns
Move one command at a time into Milo's typed function contract.
:::{/card}

:::{/cards}

## Next steps

- [[docs/build-clis/commands|CLI and commands]] — Typed command definitions and dispatch
- [[docs/build-clis/mcp|MCP server]] — Expose commands as tools
- [[docs/quality/testing|Testing]] — Schema, CLI, MCP, and verify layers
- [[docs/applied-tutorials/build-a-counter|Interactive apps]] — Build a reducer-driven terminal app
