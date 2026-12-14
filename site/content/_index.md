---
title: Milo | Typed Python commands
description: Declare parameters once and use the same function from a terminal or an MCP client. Check both interfaces before publishing.
layout: home
---

**Alpha · Python 3.14+**

```bash
pip install milo-cli
```

With uv installed, create a sample command and invoke it from a clean directory.

```bash milo-docs:skip reason=creates-a-demo-project
uvx --python 3.14 --from milo-cli milo new hello_milo
uv run --python 3.14 --with milo-cli python hello_milo/app.py greet --name World
uv run --python 3.14 --with milo-cli milo verify hello_milo/app.py --transport both
```

Look for **Hello, World!**. Change the default in the generated function and
compare the CLI help and tool schema. Review which commands the client can
invoke before registering a tool.

## Continue

- [Product overview](/product/)
- [Use cases](/use-cases/)
- [Write a command](/docs/get-started/)
- [Compare approaches](/docs/about/comparisons/)
- [Browse the documentation](/docs/)
- [How Milo works](https://github.com/lbliii/milo-cli/blob/main/docs/architecture-guide.md)
