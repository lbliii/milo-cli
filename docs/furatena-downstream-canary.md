# Furatena Downstream Canary

This advisory check runs a parked Furatena commit's milo-facing tests against
the Milo checkout under review. Furatena stays parked: the check clones one
commit, installs that lock, and does not write back to Furatena.

The GitHub job uses `continue-on-error` and is not a required status check.
The released Chirp canary is a separate exact-version receipt and does not run
this slice.

## Pins

| Project | Pin |
| --- | --- |
| Furatena | commit `57910c0` (`57910c00ee61a10b835b167cb47029a0a68eec81`) |
| Kida | `kida-templates==0.12.0`, taken from Furatena's lock |
| Python | 3.14 (`>=3.14,<3.15` at that commit) |
| Milo | this checkout, installed editable with `--no-deps` so Kida stays on 0.12.0 |

Furatena at that commit also locks `milo-cli==0.4.3` before this checkout
replaces it. Its declared range is `milo-cli>=0.4.1` and
`kida-templates>=0.11.0`.

## Run it

```bash milo-docs:skip reason=clones-pinned-furatena-and-installs-its-lockfile
make furatena-canary
```

The command needs `git`, `uv`, and CPython 3.14. It prints one JSON receipt.
The weekly and path-filtered
[`downstream-furatena.yml`](../.github/workflows/downstream-furatena.yml)
workflow runs the same target. Its job name is
`Furatena 57910c0 / Kida 0.12.0 (advisory)`.

Set `FURATENA_CANARY_PYTHON` to a CPython 3.14 executable when `uv`'s `3.14`
request would resolve to another build. The workflow does that with the
interpreter installed by `setup-uv`.

## What it runs

- `tests/test_mcp_catalog_search_app.py`
- `tests/test_fura_cli_standalone.py`
- `tests/test_content_ir_diff.py`
- `fura check --agent-only --json`
- `fura evals --json`

Those three files are the test modules at this commit that mention Milo.
Browser modules named `test_*_browser.py` are left out. One author-studio test
inside `test_fura_cli_standalone.py` is deselected: at this pin it expects
HTTP 200 for an empty source save, and the default htmx 4.0.2 path returns
422. That test does not call Milo.

`fura check --agent-only` and `fura evals` are included because a local run
finished in about a second each, with no failures. Evals skip the private
author cases unless `--include-private` is set; that skip is part of the
pinned command. The full Furatena suite is not run here, and its cost is still
unmeasured.

## Advance the Furatena ref

Pin updates are intentional compatibility reviews. Leave the Furatena
repository unchanged.

1. Choose the new parked commit and read its lock for the Kida version.
2. Update `FURATENA_REF` and `KIDA_VERSION` in
   `scripts/check_furatena_canary.py`.
3. Update the workflow job name, this page, and
   `tests/integration/test_furatena_downstream_canary.py`.
4. Re-measure the milo-facing tests, agent lint, and evals. Keep a test
   deselected only when it fails independently of Milo, and say so here.
5. Run `make furatena-canary`. Keep the job advisory.
