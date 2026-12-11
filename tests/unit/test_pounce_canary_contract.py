"""Keep the released Pounce canary's pins and contract consistent."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = json.loads(
    (ROOT / "tests" / "downstream" / "pounce_canary" / "contract.json").read_text(encoding="utf-8")
)


def test_makefile_pins_match_contract() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    target = makefile.split("pounce-canary:", 1)[1].split("\n\n", 1)[0]
    versions = CONTRACT["versions"]
    assert f"milo-cli=={versions['milo']}" in target
    assert f"bengal-pounce=={versions['pounce']}" in target
    assert "--isolated" in target
    assert "PYTHON_GIL=0" in target


def test_workflow_names_the_pinned_versions() -> None:
    workflow = (ROOT / ".github" / "workflows" / "downstream-pounce.yml").read_text(
        encoding="utf-8"
    )
    versions = CONTRACT["versions"]
    assert f"Milo {versions['milo']} / Pounce {versions['pounce']}" in workflow
    assert "make pounce-canary" in workflow


def test_contract_covers_required_surfaces() -> None:
    assert {"serve", "check", "bench"} <= set(CONTRACT["llms_txt"]["commands"])
    assert {"schema", "show"} <= set(CONTRACT["llms_txt"]["group_commands"])
    assert CONTRACT["config_schema"]["min_properties"] > 0
    assert any(argv[:2] == ["config", "show"] for argv in CONTRACT["self_printing_commands"])
    assert CONTRACT["store"]["threads"] > 1
    for version in CONTRACT["versions"].values():
        assert re.fullmatch(r"\d+\.\d+\.\d+", version)
