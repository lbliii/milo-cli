---
title: Turn a function into a command.
description: Use the parameter names, types and defaults in one Python function to
  describe a command.
layout: page
type: doc
weight: 10
---

## Save this as app.py

```python
from milo import CLI

cli = CLI(name="hello")

@cli.command("greet", description="Return a greeting")
def greet(name: str, loud: bool = False) -> str:
    """Greet someone by name.

    Args:
        name: The person to greet.
        loud: Use uppercase letters for the greeting.
    """
    message = f"Hello, {name}!"
    return message.upper() if loud else message

if __name__ == "__main__":
    cli.run()
```

## Try the default

```bash
python app.py greet --name Ada
python app.py greet --help
```

The first call returns `Hello, Ada!`. Compare the help with the function signature. The name is required and the loud option defaults to false.

[Register a command →](/docs/build-clis/commands/)
