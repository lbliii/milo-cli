---
title: "Install milo-cli with pip or uv"
nav_title: Install
description: "Set up the Milo Python package in a project or install a checkout when working on the framework."
weight: 10
draft: false
lang: en
tags: [onboarding, installation]
keywords: [installation, setup, python, uv, pip]
category: onboarding
---

The PyPI distribution is **milo-cli**; Python imports use the **`milo`** package (and the `milo` CLI entry point).

## Requirements

**Before You Start**

- [x] Python 3.14+ installed (free-threaded build recommended)
- [ ] A terminal with TTY support
- [ ] A text editor for templates

## Install

:::{tab-set}
:::{tab-item} uv
:icon: rocket
:badge: Recommended

```bash
uv pip install milo-cli
```

:::{/tab-item}

:::{tab-item} pip

```bash
pip install milo-cli
```

:::{/tab-item}

:::{tab-item} From Source
:icon: code
:badge: Development

```bash
git clone https://github.com/lbliii/milo-cli.git
cd milo-cli
uv sync --group dev --python 3.14t
```

:::{/tab-item}
:::{/tab-set}

## Verify

```bash
milo --version
```

:::{dropdown} Command not found?
:icon: alert

Ensure Python's bin directory is in your PATH:

```bash
# Check where milo was installed
python -m site --user-base

# Add to PATH if needed (add to your shell profile)
export PATH="$HOME/.local/bin:$PATH"
```

:::

## Free-threaded Python {#free-threading}

Milo is designed for Python 3.14t with the GIL disabled (PEP 703). For maximum concurrency with sagas, run with:

```bash
PYTHON_GIL=0 python your_app.py
```

:::{tip}
The `_Py_mod_gil = 0` marker in Milo's `__init__.py` signals to CPython that the module is safe to use without the GIL. Saga concurrency via `ThreadPoolExecutor` benefits directly from free-threading — no GIL contention on I/O-bound or CPU-bound effect handlers.
:::

## What gets installed

| Package | Role |
|---------|------|
| `milo` | Core framework — App, Store, Flow, Form, KeyReader |
| [kida-templates](https://lbliii.github.io/kida/) | Template engine for terminal rendering |

:::{note}
Milo has exactly **one runtime dependency** — [Kida](https://lbliii.github.io/kida/). No click, no rich, no curses. The entire input, rendering, and state management stack is built-in.
:::
