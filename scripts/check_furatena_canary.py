"""Run parked Furatena's milo-facing tests against this Milo checkout.

The Furatena tree is cloned at ``FURATENA_REF`` and left unmodified. Milo from
this checkout replaces the locked ``milo-cli`` without moving ``kida-templates``
off ``KIDA_VERSION``. The GitHub job that calls this script is advisory.
"""

# This executable prints one machine-readable CI receipt.
# ruff: noqa: T201

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

# Bump these with the workflow job name, docs/furatena-downstream-canary.md,
# and tests/integration/test_furatena_downstream_canary.py.
FURATENA_REPO = "https://github.com/lbliii/furatena.git"
FURATENA_REF = "57910c00ee61a10b835b167cb47029a0a68eec81"
KIDA_VERSION = "0.12.0"
PYTHON_REQUEST = "3.14"

MILO_FACING_TESTS = (
    "tests/test_mcp_catalog_search_app.py",
    "tests/test_fura_cli_standalone.py",
    "tests/test_content_ir_diff.py",
)
# Empty-source author save returns 422 under Furatena's default htmx 4.0.2.
# The test still expects 200 and does not call Milo.
DESELECTED_TESTS = (
    "tests/test_fura_cli_standalone.py::test_author_studio_save_create_and_route_gating",
)
DESELECT_REASON = (
    "At 57910c0 this author-studio test expects HTTP 200 for an empty source "
    "save. The default htmx 4.0.2 path returns 422. The test does not call Milo."
)

_CLONE_TIMEOUT = 180
_SYNC_TIMEOUT = 600
_PYTEST_TIMEOUT = 600
_COMMAND_TIMEOUT = 180


class CanaryError(RuntimeError):
    """Raised when the parked Furatena slice cannot be checked."""


def _executable(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        raise CanaryError(f"{name} is not on PATH.")
    return found


def _child_env() -> dict[str, str]:
    """Drop the parent uv environment so Furatena's lock stays in charge.

    ``make furatena-canary`` launches this script with ``uv run``, which sets
    ``VIRTUAL_ENV`` to Milo's environment. ``uv pip`` would then inspect Milo's
    Kida 0.13 install instead of the pinned Furatena tree.
    """
    env = os.environ.copy()
    for key in ("VIRTUAL_ENV", "UV_PROJECT", "UV_PROJECT_ENVIRONMENT"):
        env.pop(key, None)
    pythonpath = env.get("PYTHONPATH")
    if not pythonpath:
        return env
    root = ROOT.resolve()
    blocked = {root, root / "src"}
    kept = [
        part
        for part in pythonpath.split(os.pathsep)
        if part and Path(part).resolve() not in blocked
    ]
    if kept:
        env["PYTHONPATH"] = os.pathsep.join(kept)
    else:
        env.pop("PYTHONPATH", None)
    return env


def _run(
    command: list[str],
    *,
    cwd: Path,
    timeout: int,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            env=_child_env() if env is None else env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        rendered = " ".join(command)
        raise CanaryError(f"Command timed out after {timeout}s: {rendered}") from error


def _ok(
    completed: subprocess.CompletedProcess[str], message: str
) -> subprocess.CompletedProcess[str]:
    if completed.returncode == 0:
        return completed
    detail = (completed.stderr or completed.stdout or "").strip()
    raise CanaryError(f"{message} (exit {completed.returncode})\n{detail[-4000:]}")


def _git_env() -> dict[str, str]:
    env = _child_env()
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _python_request() -> str:
    return os.environ.get("FURATENA_CANARY_PYTHON", PYTHON_REQUEST)


def _clone(checkout: Path, git: str) -> str:
    env = _git_env()
    _ok(
        _run([git, "init", "-q"], cwd=checkout, timeout=_CLONE_TIMEOUT, env=env),
        "git init failed",
    )
    _ok(
        _run(
            [git, "remote", "add", "origin", FURATENA_REPO],
            cwd=checkout,
            timeout=_CLONE_TIMEOUT,
            env=env,
        ),
        "git remote add failed",
    )
    _ok(
        _run(
            [git, "fetch", "--depth", "1", "origin", FURATENA_REF],
            cwd=checkout,
            timeout=_CLONE_TIMEOUT,
            env=env,
        ),
        f"Could not fetch Furatena {FURATENA_REF} from {FURATENA_REPO}",
    )
    _ok(
        _run(
            [git, "checkout", "--detach", "FETCH_HEAD"],
            cwd=checkout,
            timeout=_CLONE_TIMEOUT,
            env=env,
        ),
        "git checkout of the pinned Furatena commit failed",
    )
    head = _ok(
        _run([git, "rev-parse", "HEAD"], cwd=checkout, timeout=30, env=env),
        "git rev-parse failed",
    ).stdout.strip()
    if head != FURATENA_REF:
        raise CanaryError(f"Fetched Furatena {head}, expected {FURATENA_REF}")
    return head


def _sync_and_install(checkout: Path, uv: str) -> None:
    _ok(
        _run(
            [
                uv,
                "sync",
                "--frozen",
                "--python",
                _python_request(),
                "--no-python-downloads",
            ],
            cwd=checkout,
            timeout=_SYNC_TIMEOUT,
        ),
        "uv sync --frozen failed. Install CPython 3.14 before retrying.",
    )
    _ok(
        _run(
            [
                uv,
                "pip",
                "install",
                "--no-deps",
                "--reinstall-package",
                "milo-cli",
                "--editable",
                str(ROOT),
            ],
            cwd=checkout,
            timeout=_SYNC_TIMEOUT,
        ),
        "Could not install this Milo checkout without dependencies",
    )


def _pip_show(checkout: Path, uv: str) -> dict[str, dict[str, str]]:
    completed = _ok(
        _run(
            [uv, "pip", "show", "kida-templates", "milo-cli"],
            cwd=checkout,
            timeout=60,
        ),
        "uv pip show failed",
    )
    packages: dict[str, dict[str, str]] = {}
    current: str | None = None
    for line in completed.stdout.splitlines():
        if line.startswith("Name: "):
            current = line.split(": ", 1)[1].strip()
            packages[current] = {}
            continue
        if current and ": " in line:
            key, value = line.split(": ", 1)
            packages[current][key.strip()] = value.strip()
    return packages


def _require_pins(packages: dict[str, dict[str, str]]) -> dict[str, str]:
    kida = packages.get("kida-templates", {})
    milo = packages.get("milo-cli", {})
    if kida.get("Version") != KIDA_VERSION:
        raise CanaryError(
            f"kida-templates must stay {KIDA_VERSION} after installing Milo; "
            f"found {kida.get('Version')!r}"
        )
    editable = milo.get("Editable project location")
    if not editable:
        raise CanaryError("milo-cli was not installed editable from this checkout")
    if Path(editable).resolve() != ROOT.resolve():
        raise CanaryError(f"Editable milo-cli resolved to {editable}, expected {ROOT}")
    version = milo.get("Version")
    if not version:
        raise CanaryError("uv pip show did not report a milo-cli version")
    return {"version": version, "editable": str(ROOT)}


def _python_info(venv_python: Path) -> dict[str, Any]:
    probe = (
        "import json, sys; "
        "print(json.dumps({'version': '.'.join(map(str, sys.version_info[:3])), "
        "'gil_enabled': bool(sys._is_gil_enabled()), "
        "'executable': sys.executable}))"
    )
    completed = _ok(
        _run([str(venv_python), "-c", probe], cwd=venv_python.parent, timeout=30),
        "Could not read the Furatena virtualenv interpreter",
    )
    info = json.loads(completed.stdout)
    if not str(info["version"]).startswith("3.14."):
        raise CanaryError(f"Furatena canary requires Python 3.14, found {info['version']}")
    return info


def _tests_mentioning_milo(checkout: Path) -> list[str]:
    found: list[str] = []
    for path in sorted((checkout / "tests").rglob("*.py")):
        if not path.name.startswith("test_"):
            continue
        if "milo" not in path.read_text(encoding="utf-8"):
            continue
        found.append(path.relative_to(checkout).as_posix())
    return found


def _browser_tests(checkout: Path) -> list[str]:
    return sorted(
        path.relative_to(checkout).as_posix()
        for path in (checkout / "tests").rglob("test_*_browser.py")
    )


def _require_test_set(mentions: list[str], browser: list[str]) -> None:
    browser_set = set(browser)
    runnable = [
        path for path in mentions if path not in browser_set and not path.endswith("_browser.py")
    ]
    if set(runnable) != set(MILO_FACING_TESTS):
        raise CanaryError(
            "Milo-facing tests at this Furatena ref differ from the canary list. "
            f"Expected {list(MILO_FACING_TESTS)}; found {runnable}."
        )


def _junit_counts(path: Path) -> dict[str, float | int]:
    # Pytest wrote this report in our temp directory during this run.
    root = ET.parse(path).getroot()  # noqa: S314
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    tests = failures = errors = skipped = 0
    duration = 0.0
    for suite in suites:
        tests += int(suite.attrib.get("tests", "0"))
        failures += int(suite.attrib.get("failures", "0"))
        errors += int(suite.attrib.get("errors", "0"))
        skipped += int(suite.attrib.get("skipped", "0"))
        duration += float(suite.attrib.get("time", "0"))
    return {
        "tests": tests,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "seconds": round(duration, 2),
    }


def _pytest(checkout: Path, venv_python: Path, junit: Path) -> dict[str, Any]:
    command = [
        str(venv_python),
        "-m",
        "pytest",
        "-q",
        "--tb=line",
        f"--junitxml={junit}",
        *MILO_FACING_TESTS,
    ]
    for node in DESELECTED_TESTS:
        command.extend(["--deselect", node])
    started = time.perf_counter()
    completed = _run(command, cwd=checkout, timeout=_PYTEST_TIMEOUT)
    elapsed = round(time.perf_counter() - started, 2)
    if completed.returncode != 0:
        detail = (completed.stdout or "") + (completed.stderr or "")
        raise CanaryError(f"pytest failed (exit {completed.returncode})\n{detail[-4000:]}")
    if not junit.is_file():
        raise CanaryError("pytest exited 0 without writing a JUnit report")
    counts = _junit_counts(junit)
    if counts["failures"] or counts["errors"]:
        raise CanaryError(f"pytest reported failures in {junit.name}: {counts}")
    counts["wall_seconds"] = elapsed
    return counts


def _command_json(
    command: list[str],
    *,
    cwd: Path,
    message: str,
) -> tuple[dict[str, Any], float]:
    started = time.perf_counter()
    completed = _run(command, cwd=cwd, timeout=_COMMAND_TIMEOUT)
    elapsed = round(time.perf_counter() - started, 2)
    _ok(completed, message)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise CanaryError(f"{message}: stdout was not JSON\n{completed.stdout[-2000:]}") from error
    if not isinstance(payload, dict):
        raise CanaryError(f"{message}: expected a JSON object")
    if payload.get("ok") is not True:
        raise CanaryError(f"{message}: {payload.get('summary') or payload}")
    return payload, elapsed


def _write_summary(markdown: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with Path(path).open("a", encoding="utf-8") as handle:
        handle.write(markdown)
        if not markdown.endswith("\n"):
            handle.write("\n")


def _summary(lines: list[str], *, error: str | None) -> str:
    body = [
        "### Furatena 57910c0 / Kida 0.12.0 (advisory)",
        "",
        "Advisory check (`continue-on-error`). Furatena is parked and is only read "
        f"at `{FURATENA_REF[:12]}`.",
        "",
        *lines,
    ]
    if error:
        body.extend(["", "Result: failed", "", "```", error[-4000:], "```"])
    else:
        body.extend(["", "Result: passed"])
    return "\n".join(body) + "\n"


def _run_canary() -> dict[str, Any]:
    git = _executable("git")
    uv = _executable("uv")
    with tempfile.TemporaryDirectory(prefix="furatena-canary-") as tmp:
        checkout = Path(tmp) / "furatena"
        checkout.mkdir()
        head = _clone(checkout, git)
        _sync_and_install(checkout, uv)
        pins = _require_pins(_pip_show(checkout, uv))
        venv_python = checkout / ".venv" / "bin" / "python"
        if not venv_python.is_file():
            raise CanaryError(f"uv sync did not create {venv_python}")
        python_info = _python_info(venv_python)
        mentions = _tests_mentioning_milo(checkout)
        browser = _browser_tests(checkout)
        _require_test_set(mentions, browser)
        junit = Path(tmp) / "junit.xml"
        pytest_counts = _pytest(checkout, venv_python, junit)
        fura = checkout / ".venv" / "bin" / "fura"
        if not fura.is_file():
            raise CanaryError("uv sync did not install the fura console script")
        agent_check, agent_check_seconds = _command_json(
            [str(fura), "check", "--agent-only", "--json"],
            cwd=checkout,
            message="fura check --agent-only failed",
        )
        agent_evals, agent_eval_seconds = _command_json(
            [str(fura), "evals", "--json"],
            cwd=checkout,
            message="fura evals failed",
        )
        eval_data = agent_evals.get("data") or {}
        if eval_data.get("fail_count", 0) != 0:
            raise CanaryError(f"fura evals reported failures: {agent_evals.get('summary')}")
        return {
            "status": "passed",
            "furatena_ref": head,
            "furatena_repo": FURATENA_REPO,
            "kida_templates": KIDA_VERSION,
            "milo": pins,
            "python": python_info,
            "tests": {
                "files": list(MILO_FACING_TESTS),
                "deselected": list(DESELECTED_TESTS),
                "deselect_reason": DESELECT_REASON,
                "browser_skipped": browser,
                **pytest_counts,
            },
            "agent_check": {
                "ok": True,
                "summary": agent_check.get("summary"),
                "seconds": agent_check_seconds,
            },
            "agent_evals": {
                "ok": True,
                "summary": agent_evals.get("summary"),
                "pass_count": eval_data.get("pass_count"),
                "fail_count": eval_data.get("fail_count"),
                "seconds": agent_eval_seconds,
            },
        }


def main() -> int:
    try:
        receipt = _run_canary()
    except CanaryError as error:
        print(f"Furatena canary failed: {error}", file=sys.stderr)
        _write_summary(_summary([], error=str(error)))
        return 1
    print(json.dumps(receipt, sort_keys=True))
    tests = receipt["tests"]
    _write_summary(
        _summary(
            [
                f"- Furatena `{receipt['furatena_ref'][:12]}` on Kida `{KIDA_VERSION}`",
                (
                    f"- Python {receipt['python']['version']} "
                    f"(GIL {'on' if receipt['python']['gil_enabled'] else 'off'})"
                ),
                (
                    f"- Pytest: {tests['tests']} tests, {tests['failures']} failures, "
                    f"{tests['seconds']}s"
                ),
                f"- Deselected: `{DESELECTED_TESTS[0]}`",
                f"- Agent lint: {receipt['agent_check']['summary']} ({receipt['agent_check']['seconds']}s)",
                (
                    f"- Agent evals: {receipt['agent_evals']['summary']} "
                    f"({receipt['agent_evals']['seconds']}s)"
                ),
            ],
            error=None,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
