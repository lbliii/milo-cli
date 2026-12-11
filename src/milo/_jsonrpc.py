"""Backwards-compatible names for ``milo.jsonrpc``.

New code should import from ``milo.jsonrpc``.
"""

from milo import jsonrpc as _public

HEADER_MISMATCH = _public.HEADER_MISMATCH
LEGACY_MCP_VERSION = _public.LEGACY_MCP_VERSION
MCP_CLIENT_CAPABILITIES_META_KEY = _public.MCP_CLIENT_CAPABILITIES_META_KEY
MCP_CLIENT_INFO_META_KEY = _public.MCP_CLIENT_INFO_META_KEY
MCP_PROTOCOL_VERSION_META_KEY = _public.MCP_PROTOCOL_VERSION_META_KEY
MCP_VERSION = _public.MCP_VERSION
MISSING_REQUIRED_CLIENT_CAPABILITY = _public.MISSING_REQUIRED_CLIENT_CAPABILITY
SUPPORTED_MCP_VERSIONS = _public.SUPPORTED_MCP_VERSIONS
UNSUPPORTED_PROTOCOL_VERSION = _public.UNSUPPORTED_PROTOCOL_VERSION
_client_progress_token = _public.client_progress_token
_parse_request = _public.parse_request
_stderr = _public.log_stderr
_write_error = _public.write_error
_write_notification = _public.write_notification
_write_result = _public.write_result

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
]
