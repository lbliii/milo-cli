---
name: verify-milo-cli-downstream
description: Verify milo-cli from the downstream stack consumer persona - Chirp, Pounce, Furatena, and Elbysodic CLIs run from temporary worktrees with this milo-cli checkout installed.
---

# Verify milo-cli - Downstream Stack Consumer Persona

Chirp (upstream/main milo-cli>=0.4.1,<0.6), Furatena (origin/main milo-cli>=0.5.1), Pounce (origin/main milo-cli>=0.4.0), and Elbysodic (origin/main milo-cli>=0.4.2) build their CLIs or MCP servers on Milo, checked 2026-12-24. Kida depends on milo-cli only for development, and LbeezrPublisher pins milo-cli==0.4.3.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream --chirp /Users/lbeezr/Developer/chirp --furatena /Users/lbeezr/Developer/furatena --pounce /Users/lbeezr/Developer/pounce --elbysodic /Users/lbeezr/Developer/elbysodic --run-id <run-id>
~~~

For each checkout: create a detached temporary worktree (Chirp upstream/main, others origin/main), run uv sync --group dev --python 3.14t, install this checkout editable with --no-deps, and confirm milo imports from this checkout with the GIL off. Chirp, Pounce, and Elbysodic: --help and --llms-txt exit 0, and --mcp answers initialize and tools/list (Elbysodic lists 0 tools by design). Pounce: config schema prints ServerConfig. Furatena: `fura mcp --describe` exits 0, and `fura mcp` stdio initialize returns furatena-catalog and tools/list returns catalog tools including semantic_search. Temporary worktrees are removed; downstream contract suites pass.

Without a checkout option, that downstream check is skipped and the report notes the skip.

Evidence: .verify-artifacts/downstream/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **Upgrade clarity:** does the changelog explain behavior changes for Chirp, Pounce, Furatena, and Elbysodic maintainers?
- **Pin ranges:** does the change require downstream projects to move their milo-cli pin?
- **Canaries:** the released-version canaries (Chirp 0.4.1, Pounce 0.4.4) do not run on PRs that change src/milo; does local downstream proof cover that gap?

See [../features/downstream.md](../features/downstream.md).
