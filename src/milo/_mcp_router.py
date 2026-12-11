"""Backwards-compatible names for ``milo.mcp_router``.

New code should import from ``milo.mcp_router``.
"""

from milo import mcp_router as _public

InvalidRequestMetadataError = _public.InvalidRequestMetadataError
MCPHandler = _public.MCPHandler
MethodNotFoundError = _public.MethodNotFoundError
ResourceNotFoundError = _public.ResourceNotFoundError
UnsupportedProtocolVersionError = _public.UnsupportedProtocolVersionError
_validate_requested_protocol = _public._validate_requested_protocol
dispatch = _public.dispatch

__all__ = [
    "InvalidRequestMetadataError",
    "MCPHandler",
    "MethodNotFoundError",
    "ResourceNotFoundError",
    "UnsupportedProtocolVersionError",
    "dispatch",
]
