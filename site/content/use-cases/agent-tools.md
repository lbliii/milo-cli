---
title: Check what an agent can call.
description: Use a harmless command to verify tool discovery and arguments before
  connecting a real workflow.
layout: page
type: doc
weight: 11
---

## Begin with a small command

Use the [greeting example](/product/commands/). Verify the app from its directory before registering it with an MCP client.

```bash
milo verify app.py --transport both
```

## Review one request

Ask the client to call `greet` with the following arguments.

```json
{"name": "Ada", "loud": true}
```

Check for `HELLO, ADA!`. Confirm that the tool expects a Boolean for `loud` and a string for `name`. Keep operations that change data out of this first test.

[Connect a client →](/docs/build-clis/mcp/)
