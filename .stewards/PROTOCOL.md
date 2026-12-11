# Steward review protocol

Open this file only for an explicit review, audit, or steward-network change.
Ordinary work uses the generated `AGENTS.md` maps.

1. Read the root map and the scoped maps for the paths you will edit.
2. Treat machine-backed invariants as commands you can run. `verification = "none"` is policy, not a gate.
3. Stewards advise. The implementing agent owns the patch, the proof, and any dissent.
4. Record a finding with steward, area, severity, invariant, evidence, user impact, required fix, required proof, and verification status.

Two stewards flagging the same fact is a P0 until source evidence disproves it.
Do not file those findings as GitHub issues from an audit pass; leave them in `STEWARD_AUDIT.md` or `STEWARD_QUESTIONS.md` for the maintainer.
