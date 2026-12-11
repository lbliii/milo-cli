"""Verify released Pounce against the released Milo it depends on.

Pounce is a large downstream Milo consumer: nested command groups, a
75-property typed config schema, llms.txt, branded help, self-printing
commands, and a Milo Store under free-threading. This canary installs exact
released versions (never this checkout) and checks those surfaces without
starting a server.
"""

# This executable prints one machine-readable CI receipt.
# ruff: noqa: T201

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "tests" / "downstream" / "pounce_canary" / "contract.json"

STORE_PROBE = """
import sys, threading
from milo import Action
from milo.state import Store
from pounce._state import Phase, server_reducer

threads, per_thread = int(sys.argv[1]), int(sys.argv[2])
store = Store(server_reducer, initial_state=None)
errors = []

def worker(offset):
    try:
        for index in range(per_thread):
            store.dispatch(Action("RELOAD_COMPLETE", payload={"generation": offset * per_thread + index}))
    except Exception as exc:  # pragma: no cover - reported to the canary
        errors.append(repr(exc))

pool = [threading.Thread(target=worker, args=(n,)) for n in range(threads)]
for thread in pool:
    thread.start()
for thread in pool:
    thread.join()
store.dispatch(Action("BANNER", payload={"effective_workers": 2, "mode_label": "thread", "gil_status": "off"}))
store.dispatch(Action("READY"))
store.dispatch(Action("SHUTDOWN_COMPLETE"))
gil = getattr(sys, "_is_gil_enabled", lambda: True)()
print(f"{len(errors)} {store.state.phase == Phase.STOPPED} {store.state.effective_workers} {gil}")
"""


class CanaryError(RuntimeError):
    """Raised when released Pounce drifts from the recorded Milo contract."""


def _contract() -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(CONTRACT_PATH.read_text(encoding="utf-8")))


def _pounce() -> tuple[str, ...]:
    script = Path(sys.executable).with_name("pounce")
    if script.exists():
        return (str(script),)
    found = shutil.which("pounce")
    if found is None:
        raise CanaryError("The released pounce console script is not installed")
    return (found,)


def _run(command: tuple[str, ...], *, surface: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.setdefault("NO_COLOR", "1")
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise CanaryError(f"[{surface}] timed out: {' '.join(command)}") from error
    _require(completed.returncode == 0, f"[{surface}] exited non-zero", completed)
    return completed


def _require(
    condition: bool,
    message: str,
    completed: subprocess.CompletedProcess[str] | None = None,
) -> None:
    if condition:
        return
    if completed is not None:
        message = (
            f"{message}\nexit={completed.returncode}\n"
            f"stdout={completed.stdout[-2000:]!r}\nstderr={completed.stderr[-2000:]!r}"
        )
    raise CanaryError(message)


def _check_installed_versions(contract: dict[str, Any]) -> None:
    expected = contract["versions"]
    installed = {
        "milo": importlib.metadata.version("milo-cli"),
        "pounce": importlib.metadata.version("bengal-pounce"),
    }
    _require(
        installed == expected,
        f"[versions] canary must use exact released versions {expected}; installed {installed}",
    )
    for dist in ("milo-cli", "bengal-pounce"):
        location = Path(str(importlib.metadata.distribution(dist).locate_file(""))).resolve()
        _require(
            not location.is_relative_to(ROOT),
            f"[versions] {dist} was imported from this checkout, not a release",
        )


def _check_free_threaded(*, required: bool) -> bool:
    checker = getattr(sys, "_is_gil_enabled", None)
    gil_enabled = True if checker is None else bool(checker())
    if required:
        _require(not gil_enabled, "[runtime] canary requires Python 3.14t with PYTHON_GIL=0")
    return not gil_enabled


def _check_cli(contract: dict[str, Any]) -> None:
    pounce = _pounce()
    expected_version = contract["versions"]["pounce"]

    version = _run((*pounce, "--version"), surface="pounce --version")
    _require(
        version.stdout.strip() == f"pounce {expected_version}",
        "[pounce --version] output drifted",
        version,
    )

    root = _run((*pounce, "--help"), surface="root help")
    offsets = []
    for name in contract["root_commands"]:
        marker = f"\n{name} "
        _require(marker in root.stdout, f"[root help] omitted command {name!r}", root)
        offsets.append(root.stdout.index(marker))
    _require(offsets == sorted(offsets), "[root help] command order drifted", root)

    group = _run((*pounce, "config", "--help"), surface="config group help")
    for name in contract["config_commands"]:
        _require(
            f"\n{name} " in group.stdout,
            f"[config group help] omitted {name!r}",
            group,
        )

    leaf = _run((*pounce, "config", "show", "--help"), surface="config show help")
    _require("--output-format" in leaf.stdout, "[config show help] omitted --output-format", leaf)


def _check_llms_txt(contract: dict[str, Any]) -> None:
    llms = _run((*_pounce(), "--llms-txt"), surface="pounce --llms-txt")
    spec = contract["llms_txt"]
    text = llms.stdout
    for name in spec["commands"]:
        _require(f"- **{name}**:" in text, f"[llms.txt] omitted command {name!r}", llms)
    _require(spec["group_heading"] in text, "[llms.txt] omitted the config group", llms)
    group_text = text.split(spec["group_heading"], 1)[1]
    for name in spec["group_commands"]:
        _require(
            f"- **{name}**:" in group_text,
            f"[llms.txt] omitted nested command config.{name}",
            llms,
        )
    for parameter in spec["parameters"]:
        _require(f"`{parameter}`" in text, f"[llms.txt] omitted parameter {parameter}", llms)


def _check_config_schema(contract: dict[str, Any]) -> int:
    completed = _run(
        (*_pounce(), "config", "schema", "--output-format", "json"),
        surface="config schema --output-format json",
    )
    try:
        schema = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise CanaryError(f"[config schema] did not print JSON: {error}") from error
    _require(isinstance(schema, dict), "[config schema] is not a JSON object")
    _require(schema.get("type") == "object", "[config schema] is not an object schema")
    properties = schema.get("properties")
    _require(isinstance(properties, dict), "[config schema] has no properties")
    spec = contract["config_schema"]
    _require(
        len(properties) >= spec["min_properties"],
        f"[config schema] shrank to {len(properties)} properties",
    )
    missing = [name for name in spec["required_properties"] if name not in properties]
    _require(not missing, f"[config schema] lost contract properties {missing}")
    return len(properties)


def _check_no_trailing_none(contract: dict[str, Any]) -> None:
    pounce = _pounce()
    for argv in contract["self_printing_commands"]:
        surface = "pounce " + " ".join(argv)
        completed = _run((*pounce, *argv), surface=surface)
        last = completed.stdout.rstrip().splitlines()[-1:] or [""]
        _require(
            last[0].strip() != "None",
            f"[{surface}] leaked a trailing None (display_result regression)",
            completed,
        )


def _check_store(contract: dict[str, Any], *, free_threaded: bool) -> None:
    spec = contract["store"]
    env = os.environ.copy()
    if free_threaded:
        env["PYTHON_GIL"] = "0"
    completed = subprocess.run(
        (
            sys.executable,
            "-c",
            STORE_PROBE,
            str(spec["threads"]),
            str(spec["dispatches_per_thread"]),
        ),
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    _require(completed.returncode == 0, "[milo store] probe crashed", completed)
    errors, stopped, workers, gil = completed.stdout.split()
    _require(errors == "0", "[milo store] concurrent dispatch raised", completed)
    _require(stopped == "True" and workers == "2", "[milo store] lifecycle drifted", completed)
    if free_threaded:
        _require(gil == "False", "[milo store] probe ran with the GIL enabled", completed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-free-threaded",
        action="store_true",
        help="Fail unless Python is running with the GIL disabled.",
    )
    args = parser.parse_args()
    contract = _contract()
    started = time.perf_counter()
    try:
        free_threaded = _check_free_threaded(required=args.require_free_threaded)
        _check_installed_versions(contract)
        _check_cli(contract)
        _check_llms_txt(contract)
        properties = _check_config_schema(contract)
        _check_no_trailing_none(contract)
        _check_store(contract, free_threaded=free_threaded)
    except (CanaryError, KeyError, OSError, ValueError) as error:
        print(f"Pounce canary failed: {error}", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "status": "passed",
                "versions": contract["versions"],
                "free_threaded": free_threaded,
                "config_schema_properties": properties,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
