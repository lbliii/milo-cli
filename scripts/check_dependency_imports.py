"""Reject private imports of sibling first-party packages.

Milo may import public names from kida and the other first-party packages.
A private segment in bengal, chirp, chirp_ui, kida, patitas, pounce, or
rosettes is internal reach into that package. Milo's own private names belong
to the internal-import ratchet. Existing sites are listed in
``scripts/dependency_import_baseline.json``. A new site fails. A site that
disappears fails until the baseline drops it.

The deprecated ``kida.environment.exceptions`` shim fails the same way.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter
from collections.abc import Iterator
from importlib.util import resolve_name
from pathlib import Path

DEFAULT_SOURCE = Path("src/milo")
DEFAULT_BASELINE = Path("scripts/dependency_import_baseline.json")
SCHEMA = 1
FIRST_PARTY_PACKAGES = frozenset(
    {"bengal", "chirp", "chirp_ui", "kida", "milo", "patitas", "pounce", "rosettes"}
)


def _literal_string_argument(call: ast.Call, position: int, name: str) -> str | None:
    value = (
        call.args[position]
        if len(call.args) > position
        else next((keyword.value for keyword in call.keywords if keyword.arg == name), None)
    )
    return value.value if isinstance(value, ast.Constant) and isinstance(value.value, str) else None


def _literal_module_name(call: ast.Call) -> str | None:
    """Recognize direct importlib.import_module calls with literal arguments."""
    match call.func:
        case ast.Attribute(value=ast.Name(id="importlib"), attr="import_module"):
            name = _literal_string_argument(call, 0, "name")
            if name is None or not name.startswith("."):
                return name
            if package := _literal_string_argument(call, 1, "package"):
                try:
                    return resolve_name(name, package)
                except ImportError:
                    return None
    return None


def _imports(tree: ast.AST) -> Iterator[tuple[int, str]]:
    for node in ast.walk(tree):
        match node:
            case ast.Import(names=names):
                for name in names:
                    yield name.lineno, name.name
            case ast.ImportFrom(module=str() as module, level=0, names=names):
                for name in names:
                    yield name.lineno, f"{module}.{name.name}"
            case ast.Call() if (module := _literal_module_name(node)) is not None:
                yield node.lineno, module


def _is_private(name: str) -> bool:
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def _dependency_import_error(name: str, own: str) -> str | None:
    package, *parts = name.split(".")
    if package == own:
        return None
    if package in FIRST_PARTY_PACKAGES and any(_is_private(part) for part in parts):
        return (
            f"private dependency import {name!r}. "
            "Use a documented public import or request a public API from the dependency."
        )
    if name == "kida.environment.exceptions" or name.startswith("kida.environment.exceptions."):
        return f"deprecated dependency import {name!r}. Use 'kida.exceptions' instead."
    return None


def _python_files(source: Path) -> list[Path]:
    return sorted(path for path in source.rglob("*.py") if "__pycache__" not in path.parts)


def _repo_root(source: Path) -> Path:
    if source.parent.name == "src":
        return source.parent.parent
    return source


def _display(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def scan(source: Path) -> tuple[Counter[tuple[str, str]], dict[tuple[str, str], int], int]:
    root = _repo_root(source)
    own = source.name
    counts: Counter[tuple[str, str]] = Counter()
    lines: dict[tuple[str, str], int] = {}
    files = _python_files(source)
    for path in files:
        tree = ast.parse(path.read_bytes(), filename=str(path))
        display = _display(path, root)
        for line, name in _imports(tree):
            if _dependency_import_error(name, own) is None:
                continue
            key = (display, name)
            counts[key] += 1
            lines.setdefault(key, line)
    return counts, lines, len(files)


def _load_baseline(path: Path) -> Counter[tuple[str, str]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"{path.as_posix()}: could not read baseline: {error}") from error
    if payload.get("schema") != SCHEMA or not isinstance(payload.get("findings"), list):
        raise ValueError(f"{path.as_posix()}: expected schema {SCHEMA} and a findings list.")
    counts: Counter[tuple[str, str]] = Counter()
    for row in payload["findings"]:
        if not isinstance(row, dict):
            raise ValueError(f"{path.as_posix()}: each finding must be an object.")
        file = row.get("path")
        symbol = row.get("symbol")
        count = row.get("count")
        if not isinstance(file, str) or not isinstance(symbol, str) or type(count) is not int:
            raise ValueError(f"{path.as_posix()}: findings need path, symbol, and integer count.")
        if count < 1:
            raise ValueError(f"{path.as_posix()}: {file} {symbol}: count must be positive.")
        key = (file, symbol)
        if key in counts:
            raise ValueError(f"{path.as_posix()}: duplicate finding {file} {symbol}.")
        counts[key] = count
    return counts


def _write_baseline(path: Path, counts: Counter[tuple[str, str]]) -> None:
    payload = {
        "schema": SCHEMA,
        "findings": [
            {"path": file, "symbol": symbol, "count": counts[(file, symbol)]}
            for file, symbol in sorted(counts)
        ],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _detail(symbol: str) -> str:
    package, *parts = symbol.split(".")
    if package in FIRST_PARTY_PACKAGES and any(_is_private(part) for part in parts):
        return (
            f"private dependency import {symbol!r}. "
            "Use a documented public import or request a public API from the dependency."
        )
    return f"deprecated dependency import {symbol!r}. Use 'kida.exceptions' instead."


def compare(
    found: Counter[tuple[str, str]],
    allowed: Counter[tuple[str, str]],
    lines: dict[tuple[str, str], int],
) -> list[str]:
    errors: list[str] = []
    for key in sorted(set(found) | set(allowed)):
        file, symbol = key
        actual = found[key]
        expected = allowed[key]
        if actual > expected:
            where = f"{file}:{lines.get(key, 1)}"
            errors.append(f"{where}: {_detail(symbol)} ({actual}, baseline allows {expected}).")
        elif actual < expected:
            errors.append(
                f"{file}: baselined dependency import {symbol!r} is gone "
                f"(baseline {expected}, found {actual}). "
                "Remove it from scripts/dependency_import_baseline.json."
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    source: Path = args.source
    baseline: Path = args.baseline
    if not source.is_dir():
        print(f"{source.as_posix()}: source directory missing or not a directory.", file=sys.stderr)
        return 2
    try:
        files = _python_files(source)
    except OSError as error:
        print(f"{source.as_posix()}: could not list Python sources: {error}", file=sys.stderr)
        return 2
    if not files:
        print(f"{source.as_posix()}: no Python source files found.", file=sys.stderr)
        return 2
    try:
        found, lines, file_count = scan(source)
    except SyntaxError as error:
        print(
            f"{error.filename}:{error.lineno}: could not parse Python source: {error.msg}",
            file=sys.stderr,
        )
        return 2
    if args.write:
        _write_baseline(baseline, found)
        print(f"Wrote {len(found)} dependency imports to {baseline.as_posix()}.")
        return 0
    try:
        allowed = _load_baseline(baseline)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    errors = compare(found, allowed, lines)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {file_count} Python files; {sum(found.values())} baselined dependency imports.")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument(
        "--write",
        action="store_true",
        help="Replace the baseline with the imports found in --source.",
    )
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
