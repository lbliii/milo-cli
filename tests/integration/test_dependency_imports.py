"""The dependency-import ratchet rejects new private sibling imports."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_dependency_imports.py"


def _run(checkout: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=checkout,
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )


def _baseline(tmp_path: Path, findings: list[dict[str, object]]) -> Path:
    path = tmp_path / "baseline.json"
    path.write_text(
        json.dumps({"schema": 1, "findings": findings}, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def _source(tmp_path: Path, text: str) -> None:
    source = tmp_path / "src" / "milo"
    source.mkdir(parents=True)
    (source / "feature.py").write_text(text, encoding="utf-8")


def test_production_tree_matches_the_baseline() -> None:
    result = _run(ROOT)
    assert result.returncode == 0, result.stderr
    assert "baselined dependency imports" in result.stdout


def test_public_kida_and_own_private_imports_pass(tmp_path: Path) -> None:
    _source(
        tmp_path,
        """\
import importlib
from kida import Environment as _Environment, __version__
from kida.exceptions import TemplateNotFoundError
from milo._cells import _width
from ._local import _helper
importlib.import_module("kida.terminal")
""",
    )
    baseline = _baseline(tmp_path, [])

    result = _run(tmp_path, "--baseline", str(baseline))
    assert result.returncode == 0, result.stderr
    assert "Checked 1 Python files" in result.stdout


def test_private_sibling_imports_fail(tmp_path: Path) -> None:
    _source(
        tmp_path,
        """\
import importlib
import kida._private as renamed
from pounce import _private as renamed
from chirp.render import _private
importlib.import_module("patitas._private")
importlib.import_module("._relative", package="kida")
from bengal import _private
""",
    )
    baseline = _baseline(tmp_path, [])

    result = _run(tmp_path, "--baseline", str(baseline))
    assert result.returncode == 1
    for name in (
        "kida._private",
        "pounce._private",
        "chirp.render._private",
        "patitas._private",
        "kida._relative",
        "bengal._private",
    ):
        assert f"private dependency import {name!r}" in result.stderr
    assert "Use a documented public import or request a public API" in result.stderr


def test_deprecated_kida_exception_shim_fails(tmp_path: Path) -> None:
    _source(
        tmp_path,
        "from kida.environment.exceptions import TemplateSyntaxError\n",
    )
    baseline = _baseline(tmp_path, [])

    result = _run(tmp_path, "--baseline", str(baseline))
    assert result.returncode == 1
    assert "deprecated dependency import 'kida.environment.exceptions.TemplateSyntaxError'" in (
        result.stderr
    )
    assert "Use 'kida.exceptions' instead." in result.stderr


def test_baselined_site_passes_until_it_disappears(tmp_path: Path) -> None:
    _source(tmp_path, "import kida._private\n")
    baseline = _baseline(
        tmp_path,
        [{"path": "src/milo/feature.py", "symbol": "kida._private", "count": 1}],
    )

    allowed = _run(tmp_path, "--baseline", str(baseline))
    assert allowed.returncode == 0, allowed.stderr

    (tmp_path / "src" / "milo" / "feature.py").write_text("import kida\n", encoding="utf-8")
    removed = _run(tmp_path, "--baseline", str(baseline))
    assert removed.returncode == 1
    assert "baselined dependency import 'kida._private' is gone" in removed.stderr


def test_write_replaces_the_baseline(tmp_path: Path) -> None:
    _source(tmp_path, "import kida._private\n")
    baseline = tmp_path / "baseline.json"

    result = _run(tmp_path, "--baseline", str(baseline), "--write")
    assert result.returncode == 0, result.stderr
    payload = json.loads(baseline.read_text(encoding="utf-8"))
    assert payload == {
        "schema": 1,
        "findings": [{"path": "src/milo/feature.py", "symbol": "kida._private", "count": 1}],
    }


def test_missing_empty_and_unparseable_source_are_check_errors(tmp_path: Path) -> None:
    missing = _run(tmp_path)
    assert missing.returncode == 2
    assert "src/milo: source directory missing" in missing.stderr

    (tmp_path / "src" / "milo").mkdir(parents=True)
    empty = _run(tmp_path)
    assert empty.returncode == 2
    assert "src/milo: no Python source files found" in empty.stderr

    (tmp_path / "src" / "milo" / "unparseable.py").write_text(
        "from kida import\n", encoding="utf-8"
    )
    parsed = _run(tmp_path)
    assert parsed.returncode == 2
    assert "could not parse Python source" in parsed.stderr
