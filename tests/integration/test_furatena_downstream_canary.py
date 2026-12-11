"""Pin, advisory CI, and documentation proof for the Furatena downstream check."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]


def test_furatena_canary_pins_match_and_stay_advisory() -> None:
    script = (_ROOT / "scripts" / "check_furatena_canary.py").read_text(encoding="utf-8")
    makefile = (_ROOT / "Makefile").read_text(encoding="utf-8")
    workflow = (_ROOT / ".github" / "workflows" / "downstream-furatena.yml").read_text(
        encoding="utf-8"
    )
    docs = (_ROOT / "docs" / "furatena-downstream-canary.md").read_text(encoding="utf-8")

    assert 'FURATENA_REF = "57910c00ee61a10b835b167cb47029a0a68eec81"' in script
    assert 'KIDA_VERSION = "0.12.0"' in script
    assert "test_author_studio_save_create_and_route_gating" in script
    assert "make furatena-canary" in makefile
    assert "57910c0" in makefile
    assert "0.12.0" in makefile

    assert "name: Furatena 57910c0 / Kida 0.12.0 (advisory)" in workflow
    assert "continue-on-error: true" in workflow
    assert 'python-version: "3.14"' in workflow
    assert "make furatena-canary" in workflow
    assert "schedule:" in workflow
    assert "workflow_dispatch:" in workflow
    assert "src/milo/**" in workflow
    assert "pyproject.toml" in workflow
    assert "\n  push:" not in workflow

    for source in (script, workflow, docs):
        assert "57910c0" in source
        assert "0.12.0" in source
    assert "parked" in docs.lower()
    assert "advisory" in docs.lower()
    assert "continue-on-error" in docs
    assert "422" in docs
    assert "test_*_browser.py" in docs
