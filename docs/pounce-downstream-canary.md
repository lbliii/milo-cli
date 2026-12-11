# Pounce downstream canary

Pounce depends on Milo for its whole command line: nested command groups, a
75-property typed config schema, llms.txt, branded help, self-printing
commands, and a Milo Store that runs under free-threading. Milo's own fixtures
can stay green while one of those surfaces breaks for Pounce, so this canary
checks the **released** versions together.

Run it with:

```bash
make pounce-canary
```

It installs exact pins in an isolated Python 3.14t environment
(`uv run --no-project --isolated`) with `PYTHON_GIL=0`, so neither package
can resolve from this checkout or an unreleased branch. No server is started.

## What it checks

- Installed `milo-cli` and `bengal-pounce` match the pins and do not come from this checkout.
- `pounce --version`, root help (command set and order), `config` group help, and `config show` leaf help.
- `pounce --llms-txt` lists `serve`, `check`, `bench`, `info`, `init`, the nested `config.schema` and `config.show` commands, and representative parameters.
- `pounce config schema --output-format json` is a valid object schema that keeps its contract properties.
- Self-printing commands (`config show`, `config schema`, `info`) never end with a stray `None`.
- Pounce's lifecycle reducer runs in a Milo `Store` with concurrent dispatch from several threads, GIL off.

The expectations live in [tests/downstream/pounce_canary/contract.json](../tests/downstream/pounce_canary/contract.json).

## Reading a failure

Every failure names the surface in brackets, for example
`[llms.txt] omitted nested command config.show` or
`[config schema] lost contract properties ['uds']`, followed by the command's
exit code and output. Decide which side moved:

- A Milo change broke Pounce: fix Milo before release.
- Pounce intentionally changed: advance the pin and the contract together.

## Advancing the pins

1. Pick released versions of both packages that work together.
2. Update the versions in `contract.json`, the `pounce-canary` target in the
   Makefile, and the job name in `.github/workflows/downstream-pounce.yml`.
   `tests/unit/test_pounce_canary_contract.py` fails if they disagree.
3. Run `make pounce-canary` and update the contract only for intended Pounce changes.

Add the canary to the release checklist: run it after each Milo release and
advance the Milo pin once the new version is on PyPI.
