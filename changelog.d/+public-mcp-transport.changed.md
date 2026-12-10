MCP transport helpers are public. JSON-RPC framing lives in `milo.jsonrpc`
(`parse_request`, `write_result`, `write_error`, `write_notification`,
`client_progress_token`, `log_stderr`, and the protocol constants). Method
dispatch lives in `milo.mcp_router` (`dispatch`, `MethodNotFoundError`,
`UnsupportedProtocolVersionError`). `milo.mcp` exports `CLIHandler`,
`call_tool`, `list_tools`, `client_supports_ui`, and `classify_exception`;
`milo.gateway` exports `GatewayHandler` and `discover_all`; `milo.mcp_apps`
exports `resource_meta_to_protocol` and `tool_meta_to_protocol`. The previous
private import paths still work.
