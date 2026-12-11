#!/usr/bin/env bash
# Run the official MCP conformance suite against Milo's Streamable HTTP
# transport (CLI.asgi_app) for the 2026-07-28 requirement set.
#
# Scenarios for protocol features Milo does not offer (image/audio content,
# completions, server-to-client input requests, and similar) are listed with a
# reason in tests/conformance/expected-failures.yml. Any other failure, or a
# baselined scenario that starts passing, fails this script.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${MILO_CONFORMANCE_PORT:-3917}"
SUITE_VERSION="${MCP_CONFORMANCE_VERSION:-0.2.0-alpha.12}"
OUT="${MILO_CONFORMANCE_OUT:-$ROOT/.conformance-results}"

cd "$ROOT"
uv run python tests/conformance/server.py "$PORT" >"$OUT.server.log" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT

for _ in $(seq 1 50); do
  if curl -s -o /dev/null "http://127.0.0.1:$PORT/mcp"; then break; fi
  sleep 0.2
done

npx -y "@modelcontextprotocol/conformance@$SUITE_VERSION" server \
  --url "http://127.0.0.1:$PORT/mcp" \
  --requirements 2026-07-28 \
  --expected-failures tests/conformance/expected-failures.yml \
  -o "$OUT"
