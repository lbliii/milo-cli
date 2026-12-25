# Security Policy

## Supported versions

Security fixes target the latest release on PyPI and the `main` branch. Older
pre-1.0 releases receive fixes only when the maintainer determines that a safe
backport is practical. Upgrade to the latest release before reporting a bug
that may already be fixed.

## Report a vulnerability privately

Email the maintainer at
[mrlawrencelane@gmail.com](mailto:mrlawrencelane@gmail.com) with the subject
`milo-cli security report`. Do not include secrets in a public issue,
discussion, pull request, test fixture, or terminal transcript.

Include enough information to reproduce and assess the report:

- affected Milo and Python versions, including whether the GIL is enabled;
- operating system and installation method;
- the smallest safe reproducer;
- expected and observed behavior;
- impact and any known preconditions;
- whether MCP stdio, gateway, registry/config paths, subprocesses, templates,
  or terminal state are involved; and
- suggested remediation, if known.

The maintainer will coordinate questions, a fix, credit, and disclosure timing
through a private channel. Please avoid public disclosure until a fixed release
or coordinated advisory is available.

## Security boundaries

Milo owns CLI/MCP dispatch, schema generation, gateway and child-process
lifecycle, registry/config persistence, terminal cleanup, and scaffolded
defaults. Applications built with Milo own their authorization, credentials,
business rules, network policy, and the safety of the functions they expose.

MCP annotations such as `readOnlyHint` and `destructiveHint` inform host policy;
they are not authorization. Keep secrets and private paths out of schemas,
llms.txt, logs, structured errors, snapshots, and examples. MCP stdout is a
JSON-RPC transport and must not contain diagnostic prints.

## Threat model for contributors and agent autonomy boundaries

This section records observed behavior and boundaries for contributors and coding agents. It does not change any security contract.

### Assets

- Integrity of MCP JSON-RPC streams on stdout.
- The filesystem outside a `milo new` target directory, and existing output files.
- Local MCP HTTP servers, which must stay reachable only from trusted local clients.
- Gateway registrations and child processes.
- Release artifacts published to PyPI as milo-cli.

### Trust boundaries and attacker capabilities

- **Untrusted MCP clients (stdio).** Observed on 24827dd: invalid JSON returned -32700 Parse error; a wrong argument type returned isError with M-INP-006; an unknown tool returned isError with M-CMD-001; the server kept serving after bad input; every stdout line was JSON-RPC.
- **Untrusted HTTP clients (MCP Streamable HTTP on 127.0.0.1).** Observed on 24827dd: disallowed Origin and Origin null 403; a non-loopback Host paired with a loopback Origin 403; wrong Content-Type 415; missing Accept 406; protocol version or Mcp-Name mismatch 400 -32020; invalid JSON 400 -32700; body over 1 MiB 413. A foreign Host without an Origin header returned 200. Legacy initialize without modern _meta returned 400. The standalone server binds to 127.0.0.1 by default and refuses unauthenticated non-loopback binds.
- **Scaffolding and files.** `milo new` rejected ../escape, a/b, absolute paths, .., .hidden, and uppercase names, and created nothing outside the target. `-o` refuses to overwrite without --force.
- **Applications.** Commands exposed over MCP run with the user's permissions; authorization belongs to the application.
- **Supply chain.** Releases publish from GitHub releases. Treat dependency and workflow changes as security-relevant.

### What coding agents may do freely

- Read repository files; run the test suite and make verify-personas.
- Start local MCP HTTP servers bound to 127.0.0.1 on ports 8775, 8776, or 8786, and stop only those servers.
- Create isolated worktrees and branches, and commit locally.

### What requires explicit owner approval

- Pushing to main, force-pushing, merging, tagging, publishing to PyPI, or changing repository or ruleset settings.
- Changing MCP transport checks, bind rules, scaffold path rules, output overwrite rules, or a public security contract.
- Binding servers to non-loopback addresses or with --allow-unauthenticated, using port 8140, or stopping processes the agent did not start.
- Running --mcp-install or --mcp-uninstall, which change the user's gateway registration.
- Sending external messages, issues, or PRs, including vulnerability reports.
