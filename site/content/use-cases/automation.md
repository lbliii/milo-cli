---
title: Share a command with your team.
description: Check how a typed command behaves in a script and from a terminal before
  building a second interface.
layout: page
type: doc
weight: 10
---

## Exercise the same behavior twice

Save the [typed example](/product/commands/) as `app.py`. Call its registered command directly from Python.

```python
from app import cli

assert cli.call("greet", name="Ada") == "Hello, Ada!"
```

## Try the terminal

```bash
python app.py greet --name Ada
```

Compare the greeting with the direct call. Use the Python value in your tests. Check terminal formatting separately when a script depends on the printed output.

[Choose an output format →](/docs/build-clis/output/)
