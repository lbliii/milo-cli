## 0.5.2 — 2027-01-01

### Changed

- MCP `tools/call` and programmatic command dispatch reuse cached Context parameter names instead of inspecting each handler signature on every call.
- The CLI migration guide now shows how to record exit codes and output streams before a parser change. The MCP tool listing reference links to a local command check.
- The README shows how to run a command, inspect discovery output and verify the MCP tool before connecting a client.
- The new getting started guide shows how to share a command between a terminal and an MCP client. Furatena provides searchable HTML and Markdown editions.
- `CLI` accepts the application name as the first positional argument, so `CLI("demo")` works the same as `CLI(name="demo")`. Other constructor parameters stay keyword-only.

### Fixed

- Default `get_env()` now publishes one shared Kida environment when many threads call it at the same time on free-threaded Python. Windows VT processing is likewise initialized once under concurrent first calls.


## 0.5.1 — 2026-12-12

### Added

- Run the official MCP 2026-07-28 conformance suite in CI on every pull request, with Node set up in its own job.

### Changed

- Allow Kida 0.14 and newer. Milo no longer caps kida-templates below 0.14, so apps can use the latest Kida alongside Milo.


## 0.5.0 — 2026-12-11

### Added

- Add a dependency-free `CLI.asgi_app()` for modern MCP Streamable HTTP, an optional Uvicorn-backed `--mcp-http` mode, strict mirrored-header and Origin validation, bearer-token/RFC 9728 hooks, request-scoped SSE progress, HTTP verifier lanes, and free-threaded parallel tool-call proof. Legacy 2025-11-25 remains available over stdio. ([#106](https://github.com/lbliii/milo-cli/issues/106))
- Add a released-version Pounce downstream canary (make pounce-canary) that pins exact Milo and Pounce releases on Python 3.14t with the GIL off and checks help, llms.txt, the config schema, self-printing commands, and Milo Store concurrency. ([#123](https://github.com/lbliii/milo-cli/issues/123))
- Actions, keys, reducer results, and structured errors import from `milo.types` and `milo.errors`. The previous `milo._types` and `milo._errors` paths still return the same objects.
- Display-cell helpers are now public in `milo.cells`, and command records
  (`CommandDef`, `LazyCommandDef`, and the related types) are public in
  `milo.command_defs`, along with `make_command_def` and `is_context_param`.
  Existing `milo._cells` and `milo._command_defs` imports keep working.
- `milo.compat`, `milo.scaffold`, and `milo.child` are the import paths for
  platform helpers, project scaffolding, and the gateway child process.
  `milo.input.is_tty` is public. The previous private modules still return the
  same objects.

### Changed

- CI coverage comments are now posted as the Kida GitHub App using a short-lived,
  repo-scoped token minted by actions/create-github-app-token; the Kida action is
  pinned to a commit SHA and never receives the App private key.
- Serve MCP 2026-07-28 alongside legacy 2025-11-25 over stdio, including stateless request metadata, modern result and cache fields, standard protocol errors, trace propagation, request-scoped MCP Apps negotiation, gateway fallback, verifier checks, and an explicit conformance matrix. ([#105](https://github.com/lbliii/milo-cli/issues/105))
- Conform to the final MCP 2026-07-28 specification: client identity is optional, every modern result names the server in _meta, server/discover and resources/templates/list carry cache hints, missing request metadata over HTTP returns Invalid params, same-origin loopback pages pass DNS-rebinding checks, argument validation covers a bounded JSON Schema 2020-12 subset and rejects unsupported keywords and remote refs, and make mcp-conformance runs the official conformance suite. The release-candidate qualifier is gone. ([#144](https://github.com/lbliii/milo-cli/issues/144))
- MCP transport helpers are public. JSON-RPC framing lives in `milo.jsonrpc`
  (`parse_request`, `write_result`, `write_error`, `write_notification`,
  `client_progress_token`, `log_stderr`, and the protocol constants). Method
  dispatch lives in `milo.mcp_router` (`dispatch`, `MethodNotFoundError`,
  `UnsupportedProtocolVersionError`). `milo.mcp` exports `CLIHandler`,
  `call_tool`, `list_tools`, `client_supports_ui`, and `classify_exception`;
  `milo.gateway` exports `GatewayHandler` and `discover_all`; `milo.mcp_apps`
  exports `resource_meta_to_protocol` and `tool_meta_to_protocol`. The previous
  private import paths still work.

### Fixed

- `--llms-txt` now includes schema-derived parameter descriptions in a readable
  per-parameter list, keeping human discovery aligned with JSON Schema and MCP
  `tools/list`. ([#124](https://github.com/lbliii/milo-cli/issues/124))


## 0.4.4 — 2026-12-10

### Changed

- Milo now supports Kida 0.13 while retaining compatibility with Kida 0.11
  and 0.12.
- PyPI Trusted Publishing keeps ``PYTHON_GIL=0`` on free-threaded build jobs
  only, never on the ``pypa/gh-action-pypi-publish`` upload job.
- README, package description, and the documentation site now center Milo on
  one typed Python function that projects to a CLI command, an MCP tool, and
  an llms.txt entry.
- Developer agent maps are generated from the steward manifest.
  CLI, MCP, and schema behavior is unchanged.

### Fixed

- MCP `notifications/progress` now echoes the client's `_meta.progressToken` and is omitted when the client did not request progress. The previous token was the tool name, which clients could not correlate. Found while designing Sunwell's stdio MCP server ([lbliii/sunwell#9](https://github.com/lbliii/sunwell/issues/9)).



## 0.4.3 — 2026-07-13

### Changed

- Widened Milo's sole runtime dependency to `kida-templates>=0.11.0,<0.13.0` after revalidating its CLI, MCP, templates, examples, and free-threaded suite on Kida 0.12. This unblocks downstream frameworks adopting Kida's typed block metadata without dropping Kida 0.11 compatibility.


## 0.4.2 — 2026-07-08

### Added

- Added an isolated Python 3.14t downstream canary pinned to released Milo 0.4.1 and Chirp 0.10.0, covering the migrated eleven-command help contract, parsing and output channels, structured dispatch, the reviewed `check`/`diff`/`routes` MCP and llms.txt allowlist, and lazy startup. ([#77](https://github.com/lbliii/milo-cli/issues/77))
- Published a mature-CLI adoption guide covering compatibility inventory, typed adapters, groups and lazy imports, help/output/exit preservation, Context and agent-surface policy, cross-dispatch proof, phased cutover, deprecation, and exact-version downstream canaries, grounded in the released Chirp receipt. ([#78](https://github.com/lbliii/milo-cli/issues/78))
- Added the Waypoint showcase core: validated intent/checkpoint metadata, atomic
  `refs/waypoint/*` storage, isolated-index worktree snapshots, competing-attempt
  inspection, conflict-safe pick, operation-level undo, and intent-aware why. ([#99](https://github.com/lbliii/milo-cli/issues/99))
- Added Waypoint's agent surface with automatic hook checkpoints, inferred agent
  identity, per-intent MCP resources, an append-only journal, streamed mutation
  progress, and real JSON-RPC conformance coverage. ([#100](https://github.com/lbliii/milo-cli/issues/100))
- Added Waypoint's human surface with an Elm-style interactive timeline,
  context-owned mutation confirmations, polished plain output, and consistent
  plain/table/JSON list modes without changing MCP structured results. ([#101](https://github.com/lbliii/milo-cli/issues/101))
- Added Waypoint's dependency-free MCP Apps attempt graph with parallel lanes,
  checkpoint inspection, gateway-safe refresh/pick calls, and structured JSON
  fallback for clients that do not negotiate Apps support. ([#102](https://github.com/lbliii/milo-cli/issues/102))
- Added a clean-checkout Waypoint replay that proves the same typed functions through hook-driven CLI checkpoints, real MCP inspection and picking, and the human TUI/MCP Apps DAG, with focused CI verification and launch documentation. ([#103](https://github.com/lbliii/milo-cli/issues/103))
- Aligned Milo with the cross-stack hygiene baseline by adding contributor and security governance, a documented unit/integration/docs test taxonomy, Hypothesis schema and reducer properties, an ordinary Python 3.14 GIL-on control lane beside Python 3.14t, and reusable CI reference patterns. ([#109](https://github.com/lbliii/milo-cli/issues/109))
- Added a reproducible Typer + FastMCP comparison fixture and a machine-checked
  public claims ledger for Milo's cross-surface, verifier, packaging,
  free-threading, and benchmark claims. ([#110](https://github.com/lbliii/milo-cli/issues/110))


## 0.4.1 — 2026-07-07

### Changed

- Raised the runtime dependency range to `kida-templates>=0.11.0,<0.12.0`, the API-compatible framework-integration checkpoint required by downstream Chirp releases.


# Changelog

All notable changes to Milo are documented here.

## 0.4.0 — 2026-07-07

### Added

- Added MCP `server/discover` support and explicit unsupported protocol-version errors so clients can prepare for stateless MCP negotiation while `2025-11-25` initialization remains supported. ([#stateless-mcp-readiness](https://github.com/lbliii/milo-cli/issues/stateless-mcp-readiness))
- Added a source-pinned Chirp CLI adoption contract with an executable parity
  fixture, five concrete Milo gap reproducers, ownership boundaries, and an
  ordered migration plan. ([#75](https://github.com/lbliii/milo-cli/issues/75))
- Added typed CLI presentation markers (`Positional` and `Option`), per-command
  `surfaces`, lazy custom version reporting, and terminal-only result renderers so
  established CLIs can adopt Milo without changing argv or protocol behavior. ([#76](https://github.com/lbliii/milo-cli/issues/76))
- Added typed MCP Apps 2026-01-26 contracts for negotiated `ui://` HTML
  resources, nested tool-to-resource metadata, deterministic security metadata,
  and structured resource errors with text-only fallback for existing clients. ([#79](https://github.com/lbliii/milo-cli/issues/79))
- Added collision-safe MCP Apps gateway proxying with negotiated child discovery,
  deterministic `ui://` rewriting, metadata-preserving resource reads, and
  repairable child lifecycle errors. ([#80](https://github.com/lbliii/milo-cli/issues/80))
- Extended `milo verify` with stable in-process, gateway, and subprocess MCP Apps
  conformance checks for negotiated capabilities, linked `ui://`
  resources, MIME/profile metadata, readable text or base64 payloads, and clean
  JSON-RPC stdout. ([#81](https://github.com/lbliii/milo-cli/issues/81))
- Expanded the framework-neutral MCP Apps example into a dependency-free
  interactive view that handles the stable host lifecycle, renders structured
  tool results, calls direct or gateway-namespaced tools, and carries focused
  CLI, schema, MCP, resource, gateway, verifier, and docs proof. ([#82](https://github.com/lbliii/milo-cli/issues/82))
- Added public `validate_arguments()` schema enforcement and completed the lazy
  public manifest for `SagaContext` and `EffectResult`. ([#85](https://github.com/lbliii/milo-cli/issues/85))
- Added host-owned `Context` output sinks, interaction policy, confirmation
  strategies, and programmatic `ctx=` injection so web servers, workers, and tests
  can run commands without touching process-global terminal streams. ([#87](https://github.com/lbliii/milo-cli/issues/87))

### Changed

- Lazy command CLIs now render root and group help without resolving leaf schemas
  and build only the selected command parser during execution. Added immutable
  `RootOptionSpec` metadata through `CLI.root_option_specs()` so custom help
  renderers share Milo's built-in and user-defined root option contract. ([#70](https://github.com/lbliii/milo-cli/issues/70))
- Reworked the README around a clean-machine 60-second proof, added an honest
  Milo/FastMCP/Typer decision guide, and prepared the launch post and demo
  recording runbook. ([#88](https://github.com/lbliii/milo-cli/issues/88))

### Fixed

- Corrected onboarding, example-index, help, form, platform-path, and version-check documentation to match direct versus gateway MCP names, generated project paths, current APIs, bundled rendering behavior, and cross-platform storage; agent-guide snippets are now covered by the docs verification gate. ([#direct-mcp-tool-name](https://github.com/lbliii/milo-cli/issues/direct-mcp-tool-name))
- Bundled command, panel, phase, and pipeline components now align and preserve wide Unicode text by display-cell width; the `panel` component also renders its documented border styles instead of failing on dynamic lookup. ([#display-cell-components](https://github.com/lbliii/milo-cli/issues/display-cell-components))
- The downloader example reducer now derives elapsed time from tick actions instead of reading the wall clock, keeping the reducer deterministic and replayable. ([#pure-downloader-reducer](https://github.com/lbliii/milo-cli/issues/pure-downloader-reducer))
- Milo's testing helpers now reject incomplete or overlong saga effect sequences, expose structured MCP repair data through `CallResult.error_data`, and pass `assert_renders(width=...)` into the template context. ([#strict-assert-saga](https://github.com/lbliii/milo-cli/issues/strict-assert-saga))
- Lazy command import failures now exit nonzero in terminal use and expose the
  structured `M-CMD-004` repair contract to programmatic and MCP callers. ([#76](https://github.com/lbliii/milo-cli/issues/76))
- Milo now enforces generated input schemas across CLI, programmatic, and MCP
  dispatch, rejects unknown arguments with structured repair data, and preserves
  middleware argument repair before validation. Nullable `anyOf` schemas now
  reject values that match neither the declared type nor `null`. ([#85](https://github.com/lbliii/milo-cli/issues/85))
- Hidden commands are now uncallable over MCP, gateway errors retain structured
  repair data, before-command hook failures are protocol-safe, and free-threaded
  effect stress tests use deterministic synchronization. ([#86](https://github.com/lbliii/milo-cli/issues/86))


## 0.3.1 — 2026-05-23

### Changed

- Bumped to `kida-templates>=0.9.0,<0.10.0`, refreshing the lockfile and release surface for Kida 0.9.
- Expanded the AGENTS.md steward network with verification-status signals, cross-cutting root concerns, known regression patterns, steward questions, and self-audit tracking. ([#steward-network](https://github.com/lbliii/milo-cli/issues/steward-network))
- Prepared the 0.3.1 release by aligning package metadata, changelog intent, and public site release notes.

### Fixed

- Strengthened `scripts/check_templates.py` to enforce Kida strict end-tag and fragile same-folder import checks in Milo's terminal-aware template environment, and cleaned the bundled component imports/error template to satisfy that gate.


## 0.3.0 — 2026-05-03

### Added

- Added migration recipes, example docs, and an opt-in Markdown snippet verifier for docs drift checks. ([#docs-migration-verifier](https://github.com/lbliii/milo-cli/issues/docs-migration-verifier))
- Added steward-priority coverage for command dispatch parity, runnable output-gallery adoption guidance, scaffolded `milo verify`, terminal cleanup, dispatch lock edges, and display-cell rendering benchmarks. ([#steward-priority-coverage](https://github.com/lbliii/milo-cli/issues/steward-priority-coverage))
- Added display-cell width template filters for terminal layouts: `cell_width`, `cell_fit`, `cell_pad`, `cell_rpad`, and `cell_truncate`. ([#terminal-cell-width](https://github.com/lbliii/milo-cli/issues/terminal-cell-width))
- Added display-cell exact topology filters for terminal templates: `rule_line`, `divider_line`, `bottom_rule`, `frame_line`, `rail_line`, `cell_fill`, `cell_meter`, `open_rule`, `open_rule_divider`, and `open_rule_end`. ([#terminal-open-rules](https://github.com/lbliii/milo-cli/issues/terminal-open-rules))
- Add silent-exception lint gate and `# silent: <reason>` annotations to prevent unlogged exception swallowing
- Adopt Kida 0.7 capabilities: `inline_components=True` and `validate_calls=True` defaults in `get_env()`; `enable_capture` opt-in kwarg on `get_env()` for static-site / capture flows; new `milo components` subcommand listing bundled and user-defined template defs (with `--json` for tooling, `--path` to scan extra dirs); `milo.live` re-exports for `LiveRenderer`, `Spinner`, `stream_to_terminal`, `terminal_env`; `kida.get_optimal_workers` now sizes the gateway, registry, and saga executor pools by workload type (IO_BOUND for I/O fan-out, RENDER for saga effects); `{% flush %}` boundaries added to `pipeline_progress` and `pipeline_detail` defs to encode streaming contract; CI gains a template compile-check via `scripts/check_templates.py`; new `examples/liverender` shows `LiveRenderer` outside the App harness; new docs page `docs/build-apps/live`.
- Agent-first improvements: structured MCP validation errors with argument/constraint context, `form_schema()` introspection helper, `llms.txt` required/optional/default markers, `docs/agent-quickstart.md`, `docs/testing.md`, and `examples/greet/` test template.
- Agent-native affordances: `milo new <name>` scaffold (app.py, tests, conftest, README), `milo verify <path>` six-check self-diagnosis (imports, CLI located, commands registered, schemas generate, in-process MCP list, subprocess MCP transport), `function_to_schema(..., warn_missing_docs=True)` surfacing undocumented typed params, README examples index with drift lint, and a Python 3.14+ preflight on `milo` with an actionable install hint instead of ImportError.

### Changed

- Reorganized the documentation site into reader-intent sections for About, Get Started, Build CLIs, Build Apps, Quality and Operations, Reference, Examples, and Applied Tutorials. ([#docs-site-ia](https://github.com/lbliii/milo-cli/issues/docs-site-ia))
- Tightened steward guidance with contract checklists, evidence-backed finding format, collateral update rules, synthesis requirements, and parity-matrix expectations for cross-surface work. ([#steward-contract-checklists](https://github.com/lbliii/milo-cli/issues/steward-contract-checklists))
- Added scoped AGENTS.md steward guidance for core Milo domains so future agent work has explicit ownership, consultation, and safety routing.
- Adopt Python 3.14+ patterns: PEP 695 type aliases in middleware, match/case in form key handlers, frozen+slotted dataclasses in tests
- Bumped to `kida-templates>=0.7.0,<0.8.0`. Kida 0.7 makes `strict_undefined=True` the default — milo's bundled templates already conformed, so no behaviour changes for callers using stock templates. User templates that relied on silent-undefined fallbacks now raise `UndefinedError` at render; opt back into the loose mode by passing `get_env(strict_undefined=False)`.

### Fixed

- Fixed command, MCP, schema, app runtime, flow, form, llms.txt, and docs regressions found in the project-wide bugbash, including Context injection parity, JSON-RPC invalid-request handling, gateway progress routing, Store shutdown/listener serialization, and CLI/schema contract drift. ([#bugbash-contracts](https://github.com/lbliii/milo-cli/issues/bugbash-contracts))


## 0.2.2 — 2026-04-13

### Added

- Added pipeline observability: `PhaseLog` dataclass with `@@PHASE_LOG` action and ring-buffer reducer for per-phase stdout/stderr capture (opt-in via `Pipeline(capture_output=True)`). New `phase_detail()` and `pipeline_detail()` kida macros for interactive TUI with cursor navigation, log scrolling, and auto-follow. `PipelineViewState` + `make_detail_reducer()` for Elm-style keyboard-driven expand/collapse interaction. `milo://pipeline/timeline` MCP resource exposes phase execution timeline as structured JSON. Gateway `--status` now shows real CLI metrics and pipeline state.

### Changed

- Bumped minimum kida-templates dependency to 0.5.0. This brings a correctness fix for variable bindings inside unrolled for-loops (affects form, select, pipeline, and component templates) and faster template compilation from cached `str.join` and filter folding.
- Optimized dispatch lock hold time by replacing SHA256 with builtin hash and deferring recording append outside the lock. Fixed `get_env()` singleton cache that was never written, reducing repeated calls from 122μs to 125ns. Added bulk task accounting for Batch effects.
- Refactored `CLI` command dispatch internals to share builtin-mode handling, command resolution, hook execution, middleware execution, generator consumption, and output writing across `run()`, `call()`, and `call_raw()` without changing the public API.

### Fixed

- Eliminate remaining sharp edges: warn on silent template/config fallbacks, validate PhasePolicy and pipeline dependencies eagerly, fix exit code on aborted confirmations (130 instead of 0), suppress `display_result=False` across all output formats, tighten Context injection type check, return `default` from `confirm()` in dry-run mode, add `fail_fast` option to hook invocation and parallel pipelines.
- Fix 7 Python 2 `except A, B:` syntax errors, replace silent exception swallowing with warnings/logging, add atomic file writes for registry and version cache, guard unhandled template lookups, and add `raise_on_error` to `Config.validate()`.
- Fix `call()` and `call_raw()` to re-raise exceptions instead of calling `sys.exit(1)`, restoring the pre-refactor behavior for programmatic invocations.
- Fix sharp edges: syntax errors, silent failures, strict APIs, tests

## 0.2.1 — 2026-04-12

### Fixed

- Fixed group bare invocation showing "Unknown command" instead of group help, and help output now lists subcommands by name instead of raw argparse internals.
- Lazy commands now propagate function signature defaults to argparse. Schema defaults are JSON-safe, boolean schema defaults are respected, boolean `default=True` parameters use `--no-xxx` flags, schema `enum` values become argparse `choices`, and a new `display_result=False` option suppresses plain-format output while preserving `--output-file` and `--format json`. `Group.lazy_command()` now supports `examples`, `confirm`, and `annotations` kwargs for parity with `CLI.lazy_command()`.

## 0.2.0 — 2026-04-10

### Added

- **Saga effects expansion** — Race (first-wins with loser cancellation), All (wait-all with fail-fast), Take (pause until action dispatched), and Debounce (cancel-and-restart timer). Fixed Python 2 exception syntax bug in pipeline handler introspection. Added gateway test suite covering namespacing, routing, proxying, idle reaping, and error handling.
- **Saga hardening** — SagaContext for structured cancellation trees, EffectResult handler registry, TakeEvery/TakeLatest higher-order effects, configurable thread pool (max_workers, on_pool_pressure), and comprehensive benchmarks and free-threading stress tests.
- **Orchestration hardening** — Timeout wrapper effect, TryCall structured error handling, and saga cancellation tokens. PhasePolicy with retry/skip/stop failure semantics, DFS cycle detection, and phase context forwarding. Per-request timeout and graceful child restart for MCP gateway. Tuple/set/frozenset schema support, `$ref` for recursive dataclasses, and fallback warnings.
- **Towncrier changelog** — Adopted Towncrier for changelog management. Fragments in `changelog.d/` are compiled into `CHANGELOG.md` at release time. CI enforces a fragment for every PR that touches `src/`.
- **Extended theme colors** — `ThemeStyle` supports 256-color (int index), truecolor (`#rrggbb` hex), and background colors (`bg` field) alongside existing named ANSI colors.
- **Pipeline TUI** — Interactive pipeline TUI in `buildpipe` example using `App` + `Store` + saga for real-time phase visualization with progress bar.
- **`pipeline_progress` macro** — Reusable `pipeline_progress(state)` component macro in `_defs.kida` for rendering `PipelineState` with phase status and progress bar.

### Changed

- **kida-templates 0.4.0** — Adopt match blocks, try/fallback error boundaries, and unless conditionals in templates; fix color detection to use public terminal_color API.

## 0.1.1 — 2026-04-02

### Added

- **Reducer combinators** — `quit_on`, `with_cursor`, `with_confirm` decorators eliminate boilerplate key handling in Elm-style reducers
- **Shell completions** — `install_completions()` generates bash/zsh/fish completions from CLI definitions
- **Doctor diagnostics** — `run_doctor()` with `Check` specs validates environment, dependencies, and config health
- **Version checking** — `check_version()` detects newer PyPI releases and prints upgrade notices (respects `NO_UPDATE_CHECK`)
- **`App.from_dir()`** — automatic template directory discovery relative to the calling file
- **`Context.run_app()`** — bridge CLI commands to interactive Elm Architecture apps
- **Built-in template macros** — `selectable_list`, `scrollable_list`, `format_time` in `components/_defs.kida`
- **`Config.validate()`** — type-check config values against spec defaults
- **Structured error handling** — `run()` shows `MiloError` code + hint; other exceptions show type + message with optional traceback
- **Command examples in help** — examples render in `HelpRenderer` and `generate_help_all()`
- **`invoke()` test helper** — split stdout/stderr for cleaner test assertions
- **Progress bars** — `CLIProgress` for long-running command feedback
- **`Context.log()`** — leveled logging to stderr (quiet/normal/verbose/debug)
- **Before/after hooks** — `HookRegistry` for command lifecycle interception
- **Confirm gates** — require user confirmation before destructive commands
- **Did-you-mean suggestions** — fuzzy match on unknown commands
- **Dry-run and output-file flags** — built-in global options for safe command execution
- **`Retry` saga effect** — retry with backoff for transient failures
- **`Config.init()` scaffolding** — generate starter config files
- **`devtool` example** — showcases doctor, hooks, examples-in-help, structured errors, and completions
- **Commands** — Lightweight `Cmd` effect type as a simpler alternative to sagas for one-shot side effects. A `Cmd` is a plain function `() -> Action | None` that runs on the thread pool.
- **Batch and Sequence combinators** — `Batch(*cmds)` runs commands concurrently; `Sequence(*cmds)` runs them serially. Both support recursive nesting.
- **`compact_cmds()`** — Helper to strip `None` entries from command tuples.
- **`TickCmd(interval)`** — Self-sustaining tick pattern. Schedules a single `@@TICK` after *interval* seconds. Return another `TickCmd` from `@@TICK` to keep ticking; omit to stop. Gives per-component, dynamic tick control.
- **`ViewState`** — Declarative terminal state (`alt_screen`, `cursor_visible`, `window_title`, `mouse_mode`). Returned via `ReducerResult(state, view=ViewState(...))`. The renderer diffs previous vs. current and applies only the changes.
- **Message filter** — `App(filter=fn)` accepts a function `(state, action) -> action | None` that intercepts actions before dispatch. Return `None` to drop, return a different action to transform.
- **Saga error recovery** — Unhandled saga exceptions now dispatch `@@SAGA_ERROR` instead of being swallowed silently. Payload: `{"error": "message", "type": "ExceptionTypeName"}`.
- **Cmd error recovery** — Unhandled `Cmd` exceptions dispatch `@@CMD_ERROR` with the same payload shape.
- **Bulletproof terminal cleanup** — Each step in `App.run()` finally block is individually guarded so a failure in one does not prevent the rest from running.
- **MCP dispatch router** — Extracted shared `_mcp_router.py` to deduplicate tool/resource/prompt dispatch between `mcp.py` and `gateway.py`
- **`spinner` example** — showcases `Cmd`, `Batch`, `TickCmd`, and `ViewState` patterns

### Changed

- **Modularized commands** — extracted `_command_defs.py` (data types) and `_cli_help.py` (help generation) from the monolithic `commands.py`
- **Shared JSON-RPC helpers** — extracted `_jsonrpc.py` with `MCP_VERSION` constant to reduce duplication in `gateway.py` and `mcp.py`
- **Unified command registration** — `_make_command_def` helper shared between CLI and Group
- **Updated all Elm examples** — counter, stopwatch, todo, filepicker, and wizard use the new combinator and `App.from_dir()` APIs
- **`ReducerResult`** — now accepts `cmds` and `view` fields alongside `sagas`
- **`Quit`** — now accepts `cmds` and `view` fields alongside `sagas`
- **`combine_reducers`** — collects `cmds` and `view` from child reducers
- **`_TerminalRenderer`** — supports `apply_view_state()` for declarative terminal feature control
- **Middleware wired into dispatch** — registered middleware now executes in `CLI.run()` and `CLI.call()` paths
- **Parallelized gateway** — health checks and gateway discovery use `ThreadPoolExecutor`
- **Lazy `walk_commands`** — converted to generators to avoid eager materialization
- **Workflow detection** — pre-computed property sets eliminate O(n²) redundant work

### Fixed

- **HelpRenderer as default formatter** — `CLI.build_parser()` and subparsers now wire `HelpRenderer` by default
- **Action group capture in help** — `_render_with_template()` uses formatter lifecycle instead of accessing parser attributes
- **Docstring propagation** — schema correctly propagates function docstrings to argparse help text
- **Package data** — `components/*.kida` included in distribution
- **Registry N+1 reads** — `doctor/check_all` uses `_health_check_entry` to batch file reads
- **MCP tool caching** — `_list_tools` cached in `run_mcp_server` to avoid recomputing on every `tools/list`
- **`execution_order()` performance** — parallel `seen` set eliminates per-iteration rebuild
- **`--version` rendering** — guards template path when no action groups are captured
- **`generate_help_all` formatting** — fixed unclosed backtick in global options section
- **uv detection** — version upgrade notices use `uv pip install` when running under uv
- **Version string drift** — `cli.py`, `mcp.py`, and `gateway.py` now use `__version__` from `__init__.py` instead of hardcoded strings
- **ViewState merging in `combine_reducers`** — multiple child reducers' ViewState fields are now merged instead of last-wins overwrite
- **Message filter + Ctrl+C** — `quit_dispatched` flag is only set after the filter passes, so filtered @@QUIT no longer locks out subsequent Ctrl+C
- **`CLI.call()` middleware context** — now provides a proper `Context` instead of `None`
- **Gateway child I/O timeout** — `_read_line()` enforces a 30-second deadline to prevent deadlocks when a child process dies mid-write
- **`ThreadPoolExecutor` shutdown** — `Store.shutdown()` now waits for pending work (`wait=True`)
- **Batch timeout** — nested `Batch` inside `Sequence` uses a 60-second timeout on `concurrent.futures.wait()`
- **Error recovery logging** — failed `@@SAGA_ERROR`/`@@CMD_ERROR` dispatches are logged at DEBUG level instead of silently swallowed
- **Before/after hook error handling** — before-command hook errors now exit with code 1; after-command hook errors are logged without crashing

## 0.1.0 — 2026-03-26

Initial release. See [release notes](https://lbliii.github.io/milo-cli/releases/0.1.0/).
