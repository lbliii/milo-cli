# Shared steward generator (kida lineage); candidate for a shared package.
"""Render compact AGENTS.md maps from the steward manifest.

Root maps stay within 40 lines (commands, gotchas, pointers). Nested maps stay
within 15 lines. Root invariants stay in the manifest so their checks can be
verified; the commands section is what ordinary work runs.
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

MARKER = "<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->"
BACKING = {"machine": "machine-backed", "manual": "manual", "none": "none"}


def load_manifest(path: Path) -> dict:
    with path.open("rb") as stream:
        return tomllib.load(stream)


def _proof(invariant: dict, checks: dict[str, dict]) -> str:
    if invariant.get("verification") == "machine":
        check_id = invariant.get("enforced_by", "?")
        invoke = checks.get(check_id, {}).get("invoke")
        if invoke:
            return f"`{invoke.replace('|', '\\|')}` (`{check_id}`)"
        return f"`{check_id}`"
    if invariant.get("evidence_file"):
        anchor = invariant.get("anchor", "")
        return f"{invariant['evidence_file']} · `{anchor}`"
    return "—"


def render_node(
    steward: dict,
    invariants: list[dict],
    checks: dict[str, dict],
    _judgment: dict,
) -> str:
    output = [
        MARKER,
        "",
        f"# Steward: {steward['id']}",
        "",
        steward.get("point_of_view", ""),
        "",
        "| Invariant | Sev | Backing | Proof |",
        "| --- | --- | --- | --- |",
    ]
    for invariant in invariants:
        statement = invariant["statement"].replace("|", "\\|")
        output.append(
            f"| {statement} | {invariant.get('severity', '')} | "
            f"{BACKING.get(invariant.get('verification'), 'none')} | {_proof(invariant, checks)} |"
        )
    guardrails = steward.get("guardrails") or []
    if guardrails:
        output.extend(["", f"Guardrail: {guardrails[0]}"])
    return "\n".join(output).rstrip() + "\n"


def render_root(data: dict, stewards: list[dict], grouped: dict[str, list[dict]]) -> str:
    output = [
        MARKER,
        "",
        f"# {data.get('network', 'Milo')}",
        "",
        data.get("intro", ""),
        "",
        "## Commands",
        "",
    ]
    output.extend(f"- {item}" for item in data.get("commands", []))
    output.extend(["", "## Gotchas", ""])
    output.extend(f"- {item}" for item in data.get("gotchas", []))
    output.extend(
        [
            "",
            "## Maps",
            "",
            "| Steward | Map | Invariants | Automated backing |",
            "| --- | --- | --- | --- |",
        ]
    )
    for steward in sorted(stewards, key=lambda item: item["id"]):
        invariants = grouped.get(steward["id"], [])
        machine = sum(item.get("verification") == "machine" for item in invariants)
        percent = f"{100 * machine // len(invariants)}%" if invariants else "—"
        output.append(f"| {steward['id']} | `{steward['path']}` | {len(invariants)} | {percent} |")
    output.extend(["", "Audit only: [.stewards/PROTOCOL.md](.stewards/PROTOCOL.md)."])
    return "\n".join(output).rstrip() + "\n"


def build_maps(data: dict) -> dict[str, str]:
    stewards = data.get("steward", [])
    grouped: dict[str, list[dict]] = {}
    for invariant in data.get("invariant", []):
        grouped.setdefault(invariant.get("steward", ""), []).append(invariant)
    maps: dict[str, str] = {}
    for steward in stewards:
        if steward["id"] == "root":
            maps[steward["path"]] = render_root(data, stewards, grouped)
        else:
            maps[steward["path"]] = render_node(
                steward,
                grouped.get(steward["id"], []),
                data.get("check", {}),
                data.get("judgment", {}).get(steward["id"], {}),
            )
    return maps


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).parents[1])
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--print", dest="print_id")
    args = parser.parse_args()
    repo = args.repo.resolve()
    manifest = args.manifest or repo / ".stewards" / "manifest.toml"
    data = load_manifest(manifest)
    maps = build_maps(data)
    if args.print_id:
        steward = next(
            (item for item in data.get("steward", []) if item["id"] == args.print_id), None
        )
        if not steward:
            sys.stderr.write(f"unknown steward: {args.print_id}\n")
            return 2
        sys.stdout.write(maps[steward["path"]])
        return 0
    stale = [
        path
        for path, content in maps.items()
        if not (repo / path).exists() or (repo / path).read_text() != content
    ]
    if args.check:
        if stale:
            sys.stdout.write("STALE maps: " + ", ".join(stale) + "\n")
            return 1
        sys.stdout.write(f"OK all {len(maps)} maps current.\n")
        return 0
    for path, content in maps.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    sys.stdout.write(f"projected {len(maps)} maps ({len(stale)} changed).\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
