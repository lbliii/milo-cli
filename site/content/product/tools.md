---
title: Give agents a typed interface.
description: Inspect the input contract a client sees before you expose a command
  as a tool.
layout: page
type: doc
weight: 11
---

## Read the schema with the code

Start with the [greeting command](/product/commands/). The function takes a required string and an optional Boolean. Here is a shortened view of its inputs.

```json
{
  "properties": {
    "name": {"type": "string"},
    "loud": {"type": "boolean", "default": false}
  },
  "required": ["name"]
}
```

## Check the running command

```bash
milo verify app.py --transport both
```

Compare the exposed tool list with the commands you intend to make available. Review side effects and access separately before connecting a client.

[Inspect the MCP interface →](/docs/build-clis/mcp/)
