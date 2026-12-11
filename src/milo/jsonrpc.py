"""JSON-RPC framing shared by Milo's MCP transports.

Stdout is one JSON-RPC message per line. Diagnostics go to stderr.
"""

from __future__ import annotations

import json
import sys
from typing import Any

MCP_VERSION = "2026-07-28"
LEGACY_MCP_VERSION = "2025-11-25"
SUPPORTED_MCP_VERSIONS = (MCP_VERSION, LEGACY_MCP_VERSION)
MCP_PROTOCOL_VERSION_META_KEY = "io.modelcontextprotocol/protocolVersion"
MCP_CLIENT_INFO_META_KEY = "io.modelcontextprotocol/clientInfo"
MCP_CLIENT_CAPABILITIES_META_KEY = "io.modelcontextprotocol/clientCapabilities"
UNSUPPORTED_PROTOCOL_VERSION = -32022
HEADER_MISMATCH = -32020
MISSING_REQUIRED_CLIENT_CAPABILITY = -32021

__all__ = [
    "HEADER_MISMATCH",
    "LEGACY_MCP_VERSION",
    "MCP_CLIENT_CAPABILITIES_META_KEY",
    "MCP_CLIENT_INFO_META_KEY",
    "MCP_PROTOCOL_VERSION_META_KEY",
    "MCP_VERSION",
    "MISSING_REQUIRED_CLIENT_CAPABILITY",
    "SUPPORTED_MCP_VERSIONS",
    "UNSUPPORTED_PROTOCOL_VERSION",
    "client_progress_token",
    "log_stderr",
    "parse_request",
    "write_error",
    "write_notification",
    "write_result",
]


def client_progress_token(params: dict[str, Any]) -> str | int | None:
    """Return the client's MCP progress token, if this call asked for progress.

    The token lives at ``params._meta.progressToken`` and must be a string or
    integer. ``0`` is a valid token. Booleans are not integers here. A missing
    or non-conforming token means the server must not emit
    ``notifications/progress``.
    """
    meta = params.get("_meta")
    if not isinstance(meta, dict):
        return None
    token = meta.get("progressToken")
    if isinstance(token, bool) or not isinstance(token, (str, int)):
        return None
    return token


def parse_request(line: str) -> tuple[Any, str, dict[str, Any], bool] | None:
    """Parse and validate one JSON-RPC request line.

    Returns ``(id, method, params, is_notification)`` or ``None`` after writing
    a JSON-RPC error response for malformed input.
    """
    try:
        request = json.loads(line)
    except json.JSONDecodeError:
        write_error(None, -32700, "Parse error")
        return None

    if not isinstance(request, dict):
        write_error(None, -32600, "Invalid Request")
        return None

    method = request.get("method")
    if not isinstance(method, str) or not method:
        write_error(request.get("id"), -32600, "Invalid Request")
        return None

    params = request.get("params", {})
    if params is None:
        params = {}
    if not isinstance(params, dict):
        write_error(request.get("id"), -32602, "Invalid params")
        return None

    return request.get("id"), method, params, "id" not in request


def write_result(req_id: Any, result: dict[str, Any]) -> None:
    response = {"jsonrpc": "2.0", "id": req_id, "result": result}
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()


def write_error(
    req_id: Any, code: int, message: str, *, data: dict[str, Any] | None = None
) -> None:
    error_obj: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        error_obj["data"] = data
    response = {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": error_obj,
    }
    sys.stdout.write(json.dumps(response) + "\n")
    sys.stdout.flush()


def write_notification(method: str, params: dict[str, Any]) -> None:
    """Write a JSON-RPC notification (no id field, no response expected)."""
    notification = {"jsonrpc": "2.0", "method": method, "params": params}
    sys.stdout.write(json.dumps(notification) + "\n")
    sys.stdout.flush()


def log_stderr(message: str) -> None:
    sys.stderr.write(message + "\n")
    sys.stderr.flush()
