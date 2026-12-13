# How Milo works

Annotations, defaults and constraints form one command contract. CLI parsing, direct dispatch and MCP project that contract differently. Human help belongs on the terminal and protocol output must stay machine-readable.

## Follow a change

Change a default and compare help, schema and a direct call with the argument omitted. Verify which capabilities are registered before connecting a client.

Start with the [focused tests](../tests/test_command_contract.py) and the [design or integration notes](../docs/agent-quickstart.md).
Exercise the [first example](../README.md) from an installed package as well.

## Publish the guide

Edit public Markdown in [site/content](../site/content). Engineering notes stay outside
the public mount. The [Pages workflow](../.github/workflows/pages.yml) builds the
site in a separate Furatena environment on free-threaded Python 3.14.
To preview from the repository root, create a separate checkout once. The
revision below matches the Pages workflow. Use the same revision for both.

```sh
git clone --no-checkout https://github.com/lbliii/furatena.git .publisher
git -C .publisher checkout --detach 997df9da28d7d1a9ecdd2da175551753bc0786dc
uv sync --project .publisher --python 3.14t --locked --no-dev
export PYTHON_GIL=0
.publisher/.venv/bin/fura --app-root site serve --author
```

Stop the preview and run the following from the same shell for a static build.
A fresh directory keeps prior exports out of the artifact.

```sh
export FURA_OUTPUT_ROOT="$(mktemp -d)"
fura=.publisher/.venv/bin/fura
"$fura" --app-root site check --content-only --warnings-as-errors
"$fura" --app-root site export --fresh --base-path /milo-cli --base-url https://lbliii.github.io/milo-cli
.publisher/.venv/bin/python site/verify_pages.py
```

Before switching, compare the guide, Markdown copy and search entry. Check a
deep link from the prior release. If a route or visibility check fails, restore
the last verified Pages artifact and revert the publishing change.
