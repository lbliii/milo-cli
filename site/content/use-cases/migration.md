---
title: Migrate one command at a time.
description: Preserve a familiar invocation while moving its implementation to a typed
  handler.
layout: page
type: doc
weight: 12
---

## Record the old behavior

Save a typical invocation, its help and a failure case. Pick a read-only command with a result you can check directly.

```bash
python app.py greet --help
python app.py greet --name Ada
```

## Compare the replacement

Port that command using the [typed command example](/product/commands/). Compare option spelling, defaults, exit status and output. Try omitting the required name. Check the error before replacing a script that other people run.

The migration guides cover [Click](/docs/get-started/migrate-existing-cli/from-click/), [Typer](/docs/get-started/migrate-existing-cli/from-typer/) and [argparse](/docs/get-started/migrate-existing-cli/from-argparse/).

[Choose a migration path →](/docs/get-started/migrate-existing-cli/)
