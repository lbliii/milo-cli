# Milo

Agent instructions: [AGENTS.md](AGENTS.md).

Maps are generated from `.stewards/manifest.toml`. Refresh with `uv run python .stewards/project.py`.

```bash
make preflight
make test
```

Product, design, and security principles live in [docs/PRODUCT.md](docs/PRODUCT.md),
[docs/DESIGN.md](docs/DESIGN.md), and [SECURITY.md](SECURITY.md).
Persona-based end-to-end verification skills live in
[.cursor/skills/verify-milo-cli/SKILL.md](.cursor/skills/verify-milo-cli/SKILL.md)
(Codex symlink at `.agents/skills/verify-milo-cli`); run
`make verify-personas CHIRP=<chirp checkout> FURATENA=<furatena checkout> POUNCE=<pounce checkout> ELBYSODIC=<elbysodic checkout>`.
CI baseline: [docs/maintenance/BASELINE.md](docs/maintenance/BASELINE.md).
