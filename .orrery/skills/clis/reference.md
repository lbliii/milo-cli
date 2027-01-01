# milo-cli reference

Checked against milo-cli 0.5.1 (`src/milo`). Import package `milo`. Console script `milo`.

## Install

| Item | Value |
| --- | --- |
| PyPI | `milo-cli` |
| Import | `from milo import CLI` |
| Python | `>=3.14` |
| Runtime dep | `kida-templates>=0.11.0` |
| Extra `http` | `uvicorn>=0.51.0,<0.52.0` for `--mcp-http` |
| Extra `yaml` | `pyyaml>=6.0` |
| Extra `watch` | `watchfiles>=1.0` |

## `milo` CLI

```
milo [-h] [--version] {new,verify,dev,components,replay} ...
```

| Command | Signature |
| --- | --- |
| `milo new` | `milo new NAME [--dir DIR]` (`-d`). `NAME` must match `^[a-z][a-z0-9_]*$`. |
| `milo verify` | `milo verify TARGET [--timeout SECONDS] [--transport {stdio,http,both}]`. Defaults: timeout `5.0`, transport `stdio`. `TARGET` is a `.py` path or `module:attr`. |
| `milo dev` | `milo dev APP [--watch DIR] [--poll SECONDS]`. `APP` is `module:attribute`. `-w` appends watch dirs. Poll default `0.5`. |
| `milo components` | `milo components [--path DIR] [--json]`. `-p` is repeatable. |
| `milo replay` | `milo replay SESSION [--reducer module:attr] [--speed N] [--step] [--diff] [--assert]`. `-r`, `-s`, `-d`. |

`milo verify` exits 0 on warnings, 1 on failures. Stdio report has 10 checks; `--transport both` adds HTTP checks.

## App root flags

Every `CLI.run()` app accepts:

| Flag | Role |
| --- | --- |
| `-h`, `--help` | Help |
| `--version` | Present when `CLI(..., version=...)` or `version_report=` is set |
| `--llms-txt` | Discovery catalog |
| `--mcp` | Stdio JSON-RPC MCP server |
| `--mcp-http` | Streamable HTTP MCP; needs `milo-cli[http]` |
| `--host` | HTTP bind host, default `127.0.0.1` |
| `--port` | HTTP bind port, default `8000` |
| `--allow-unauthenticated` | Permit non-loopback `--mcp-http` |
| `--mcp-install` / `--mcp-uninstall` | Gateway registration |
| `--completions {bash,zsh,fish,powershell}` | Shell completion script |
| `-v`, `--verbose` | Count; `-vv` is debug |
| `-q`, `--quiet` | Suppress non-error output |
| `--no-color` | Disable color |
| `-n`, `--dry-run` | Dry run |
| `-o`, `--output-file FILE` | Write stdout to FILE |
| `--force` | Overwrite `--output-file` |

Each command also accepts `--format {plain,json,table}` (default `plain`).

## Python API

### `CLI`

```python
CLI(
    name: str = "",
    *,
    description: str = "",
    version: str = "",
    version_flags: tuple[str, ...] | list[str] = ("--version",),
    version_report: Callable[[], str] | None = None,
)
```

`name` may be positional or keyword: `CLI("demo")` and `CLI(name="demo")`. Other parameters stay keyword-only. Empty `name` becomes `"app"`.

### Registration

```python
@cli.command(
    name: str,
    *,
    description: str = "",
    aliases: tuple[str, ...] | list[str] = (),
    tags: tuple[str, ...] | list[str] = (),
    hidden: bool = False,
    surfaces: tuple[CommandSurface, ...] | list[CommandSurface] = ("cli", "mcp", "llms"),
    examples: tuple[dict[str, Any], ...] | list[dict[str, Any]] = (),
    confirm: str = "",
    annotations: dict[str, Any] | None = None,
    ui: MCPAppToolMeta | None = None,
    display_result: bool = True,
    terminal_renderer: Callable[[Any, Context], str] | None = None,
)

cli.lazy_command(
    name: str,
    import_path: str,
    *,
    description: str = "",
    schema: dict[str, Any] | None = None,
    aliases=...,
    tags=...,
    hidden=False,
    surfaces=("cli", "mcp", "llms"),
    examples=(),
    confirm="",
    annotations=None,
    ui=None,
    display_result=True,
    terminal_renderer=None,
) -> LazyCommandDef

cli.group(
    name: str,
    *,
    description: str = "",
    aliases: tuple[str, ...] | list[str] = (),
    hidden: bool = False,
) -> Group

cli.resource(uri: str, *, name: str = "", description: str = "", mime_type: str = "text/plain")
cli.ui_resource(uri: str, *, name: str = "", description: str = "", meta: MCPAppResourceMeta | None = None)
cli.prompt(name: str, *, description: str = "", arguments: tuple[dict[str, Any], ...] | list[dict[str, Any]] = ())
cli.global_option(name: str, *, short: str = "", option_type: type = str, default=None, description: str = "", is_flag: bool = False)
cli.before_command(fn)  # fn(ctx, command_name, kwargs) -> kwargs
cli.after_command(fn)   # fn(ctx, command_name, result)
```

`Group.command` matches `@cli.command` except it has no `annotations=` parameter. Nested groups: `group.group(...)`.

`CommandSurface` is `"cli" | "mcp" | "llms"`.

MCP `annotations` keys: `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`.

### Dispatch

```python
cli.run(argv: list[str] | None = None) -> Any
cli.invoke(argv: list[str]) -> InvokeResult
cli.call(command_name: str, *, ctx: Context | None = None, **kwargs) -> Any
cli.call_raw(command_name: str, *, ctx: Context | None = None, **kwargs) -> Any
cli.asgi_app(
    *,
    path: str = "/mcp",
    token_validator: BearerTokenValidator | None = None,
    protected_resource_metadata: Mapping[str, Any] | None = None,
    allowed_origins: Iterable[str] = (),
    max_request_bytes: int = 1_048_576,
) -> MCPASGIApp
```

`InvokeResult` fields: `output`, `exit_code`, `result`, `exception`, `stderr`.

`call()` consumes generator commands. `call_raw()` returns the generator so MCP can stream `Progress`.

### Schema helpers

```python
function_to_schema(func, *, strict: bool = False, warn_missing_docs: bool = False) -> dict
validate_arguments(schema: dict[str, Any], arguments: Mapping[str, Any]) -> dict[str, Any]
```

`Annotated` markers: `MinLen`, `MaxLen`, `Gt`, `Lt`, `Ge`, `Le`, `Pattern`, `Description`, `Positional(metavar="")`, `Option(aliases=(), metavar="")`.

Omitted from schemas: parameters annotated `Context`, and any parameter named `ctx`.

Supported annotations include `str`, `int`, `float`, `bool`, `list[T]`, `dict[str, T]`, `X | None`, `Enum`, `Literal`, dataclass, `TypedDict`.

### Context and errors

```python
ctx.log(message: str, *, level: int = 0) -> None
ctx.info(message: str) -> None
ctx.error(message: str) -> None
ctx.progress(total: int = 0, *, label: str = "") -> CLIProgress

MiloError(code: ErrorCode, message: str, *, suggestion="", context=None, docs_url="", argument=None, constraint=None)
```

Input codes: `M-INP-004` required, `M-INP-005` unexpected, `M-INP-006` type, `M-INP-007` constraint. Lazy import failure: `M-CMD-004`.

MCP tool failures include `errorData` with `argument`, `reason`, `suggestion`, and often `schema` or `constraint`. Parse those fields.

### Streaming

```python
from milo.streaming import Progress
Progress(status: str, step: int = 0, total: int = 0)
```

Yield `Progress` from a generator command. MCP emits `notifications/progress` only when the client sent `params._meta.progressToken`.

### Verify (library)

```python
from milo.verify import verify
verify(target: str, *, timeout: float = 5.0, transport: Literal["stdio", "http", "both"] = "stdio") -> VerifyReport
```

`VerifyReport.exit_code` is 1 iff any check failed.

## Handler rules

- CLI flag for `param_name` is `--param-name` with underscores turned into hyphens.
- `Annotated[T, Positional("NAME")]` keeps the Python name in MCP and uses a positional CLI argument.
- `Option(aliases=("-n",))` adds CLI aliases only.
- Return JSON-serializable values. Strings print as text; other values serialize for `--format json` and MCP `structuredContent`.
