# MCP 2026-07-28 conformance audit

Status: **conforms to the final MCP 2026-07-28 specification** for every
feature Milo advertises.

Milo's stdio server, gateway, and Streamable HTTP binding (CLI.asgi_app())
implement the final 2026-07-28 revision while retaining the 2025-11-25
handshake for legacy stdio clients. The audit below was re-run against the
final schema and the official conformance suite (requirement set
2026-07-28). Features Milo does not offer are listed, with reasons, in
[tests/conformance/expected-failures.yml](../tests/conformance/expected-failures.yml).

Authoritative inputs:

- [2026-07-28 specification announcement](https://blog.modelcontextprotocol.io/posts/2026-07-28/)
- [2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28)
- [changes from 2025-11-25](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- [JSON Schema usage](https://modelcontextprotocol.io/specification/2026-07-28/basic#json-schema-usage)
- [stdio and Streamable HTTP transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports)
- [official conformance suite](https://github.com/modelcontextprotocol/conformance)
- [MCP Apps extension](https://modelcontextprotocol.io/extensions/apps/overview)

## Revision and result matrix

| Contract | 2026-07-28 stdio | 2025-11-25 stdio | Evidence / status |
|---|---|---|---|
| Version discovery | `server/discover` advertises modern first, then legacy | A probe may precede fallback | Router, child, gateway, verifier, and conformance tests: implemented |
| Lifecycle | No `initialize` or `notifications/initialized` | Existing two-message handshake preserved | Modern removed methods reject with `-32601`; legacy regression tests unchanged |
| Request identity | Every request requires protocol version and client capabilities in `_meta`; client info is optional (SHOULD) but must be well formed when sent | Metadata remains optional | Missing required fields reject with `-32602` (HTTP 400, never a header mismatch); implemented |
| Server identity | Every modern result carries `io.modelcontextprotocol/serverInfo` in `_meta` | `serverInfo` in `initialize` result | Leaf server and gateway; implemented |
| Unsupported revision | `-32022` with requested and supported revisions | Same when an explicit unsupported revision is supplied | Implemented |
| Result discrimination | Every ordinary result carries `resultType: "complete"` | Older response shape preserved | Implemented; Milo does not emit `input_required` because it exposes no server-to-client request API |
| Cache hints | `server/discover`, `tools/list`, `resources/list`, `resources/templates/list`, and `prompts/list` use `ttlMs: 30000`, `cacheScope: "private"`; resource reads use `ttlMs: 0`, private | Cache fields omitted | Implemented for every `CacheableResult` method; `resources/templates/list` returns an empty list because Milo has no URI templates |
| Resource not found | `-32602` Invalid params | `-32602` | Implemented and verified through leaf and gateway paths |
| Tool ordering | Registration order is deterministic | Same | Implemented and regression-tested |
| Trace context | `traceparent`, `tracestate`, and `baggage` remain in request context and cross the gateway | Preserved when supplied | Implemented; Milo creates no OpenTelemetry spans itself |
| Client capability scope | Read from each request; no connection-scoped modern state | Captured during `initialize` | Implemented; MCP Apps has concurrent no-leak proof under `PYTHON_GIL=0` |

## Feature audit

| RC feature | Milo decision | Status |
|---|---|---|
| `subscriptions/listen` | Milo advertises no list-change or resource-subscription capability, so it has no subscription stream to migrate. | Not advertised; not applicable to current surface |
| Multi round-trip requests | Milo has no elicitation, sampling, or roots request API and therefore never returns `input_required`. | Not advertised; no legacy behavior to migrate |
| Roots, Sampling, Logging | Milo did not implement these deprecated capabilities. Stdio diagnostics continue on stderr. | No deprecated dependency |
| MCP Apps | Keep official extension ID `io.modelcontextprotocol/ui`; negotiate per request in modern mode and during `initialize` in legacy mode. | Implemented in leaf server, gateway, verifier, example, and tests |
| Tasks extension | Do not fold long-running job semantics into the core revision migration. | Tracked separately in [#108](https://github.com/lbliii/milo-cli/issues/108) |
| JSON Schema 2020-12 | Bounded subset, decided in #144 (see below). | Implemented; unsupported keywords are rejected, never treated as permissive |
| DNS rebinding | Exact Origin allowlist, plus same-origin loopback pages (Origin and Host both loopback and equal, loopback peer). Rebinding requests carry a foreign Origin or Host and get HTTP 403. | Implemented; official `dns-rebinding-protection` scenario passes |
| Streamable HTTP headers and errors | `CLI.asgi_app()` validates `Mcp-Method`, `Mcp-Name`, `MCP-Protocol-Version`, Base64 sentinel values, recognized `Mcp-Param-*` headers, Origin, media types, and bounded bodies. Header disagreement returns HTTP 400 / `-32020`; unknown methods return HTTP 404 / `-32601`. | Implemented for modern POST request/response and request-scoped SSE; legacy HTTP sessions/GET streams intentionally unsupported |
| HTTP authorization | Sync/async bearer-token callback, header-only tokens, RFC 9728 protected-resource metadata and challenge URL, and exact Origin allowlist. The callback owns signature, issuer, audience, expiry, and scope policy. | Implemented as opt-in ASGI hooks; standalone non-loopback binds require an explicit unsafe override |

## Stdio mapping decision

Modern stdio uses one JSON-RPC object per line exactly as before, but each
request is self-contained. A client should send a modern `server/discover`
probe with the required metadata. If the server returns Method not found, the
client falls back on the same process to the 2025-11-25 `initialize` handshake.
After modern selection, Milo does not retain protocol version, client identity,
or capabilities as connection state; the request `_meta` envelope is the
authority.

The gateway follows the same probe/fallback algorithm for each child. Modern
child requests use gateway identity metadata and preserve incoming trace
context. Legacy children keep their initialized connection behavior.

## JSON Schema 2020-12 decision

Milo validates a **bounded 2020-12 subset** and rejects everything else with a
clear error. It never fetches a remote schema and never treats an unknown
keyword as "allow anything".

- Supported: `type` (single or list), `enum`, `const`, string, number
  (including `multipleOf`), array (`items`, `prefixItems`, `contains`,
  `minContains`, `maxContains`, `uniqueItems`), and object (`required`,
  `properties`, `additionalProperties`, `patternProperties`,
  `propertyNames`, `dependentRequired`, `minProperties`, `maxProperties`)
  constraints; local `$ref` by JSON pointer with sibling keywords; `anyOf`,
  `allOf`, `oneOf`, `not`, and `if`/`then`/`else`.
- Rejected with `UnsupportedSchemaError`: `$dynamicRef`, `$dynamicAnchor`,
  `$recursiveRef`, `$recursiveAnchor`, `unevaluatedProperties`,
  `unevaluatedItems`, `dependentSchemas`, non-local or unresolvable `$ref`,
  and any `$schema` dialect other than 2020-12.
- Bounds: schemas deeper than `MAX_SCHEMA_DEPTH` (64) are rejected, and one
  call stops after `MAX_SCHEMA_EVALUATIONS` (10,000) subschema checks.

`milo.schema.check_schema_support(schema)` returns the same problem list for
tooling and tests.

## Official conformance suite

Run `make mcp-conformance` (or `scripts/run_mcp_conformance.sh`). It serves
[tests/conformance/server.py](../tests/conformance/server.py) through
`CLI.asgi_app()` and runs `@modelcontextprotocol/conformance` with
`--requirements 2026-07-28` against the documented baseline. The script fails
on any unexpected failure and on any baselined scenario that starts passing.

Results on the final suite: every scenario for a feature Milo advertises
passes, including `server-stateless`, `tools-list`, `tools-call-simple-text`,
`tools-call-error`, `resources-list`, `resources-read-text`,
`sep-2164-resource-not-found`, `prompts-list`, `prompts-get-simple`,
`prompts-get-with-args`, `dns-rebinding-protection`, `caching`,
`server-sse-multiple-streams`, and `http-header-validation`. Baselined
scenarios cover media content blocks, completions, resource templates,
binary resources, and Multi Round-Trip Requests, which Milo does not offer.

The official suite drives servers over HTTP only. Stdio is covered by the
same router (one dispatch path for both transports), Milo's own conformance
tests in tests/unit/test_mcp_2026_conformance.py, and `milo verify`.

## Closure checklist

- [x] Modern and legacy routing, discovery, error, result, cache, trace, and extension tests
- [x] `milo verify` checks modern discovery/cache metadata and a real legacy fallback
- [x] Scaffold and examples run through the verifier
- [x] Free-threaded concurrent MCP Apps capability-isolation proof
- [x] Dependency-free ASGI HTTP parity, header/auth boundary tests, and parallel 3.14t tool-call proof
- [x] Full JSON Schema 2020-12 acceptance and bounded validation decision ([decision](#json-schema-2020-12-decision), tests/unit/test_schema_2020_12.py)
- [x] Re-run the audit against the July 28 final schema and official conformance suite ([results](#official-conformance-suite), `make mcp-conformance`)
- [x] Remove the release-candidate qualifier only after both blockers pass

## Features out of scope for now

Lawrence decided on December 11, 2026 that the following MCP features are out
of scope for now, and go on the roadmap only when an app actually needs one:

- Image, audio, embedded-resource, and mixed media content in tools, resources,
  and prompts (`tools-call-image`, `tools-call-audio`,
  `tools-call-embedded-resource`, `tools-call-mixed-content`,
  `prompts-get-embedded-resource`, `prompts-get-with-image`).
- Autocomplete (`completion-complete`).
- Tools that ask the client for input mid-call, Multi Round-Trip Requests
  (`input-required-result-*`).
