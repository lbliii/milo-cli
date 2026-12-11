"""Tests for milo._child — persistent child process."""

from __future__ import annotations

import io
import json
import subprocess
from unittest.mock import MagicMock, patch

from milo import MCP_APPS_EXTENSION_ID, MCP_APPS_MIME_TYPE
from milo._child import ChildProcess


def _make_mock_popen(responses: list[dict]) -> MagicMock:
    """Create a mock Popen that returns JSON-RPC responses line by line."""
    mock = MagicMock()
    mock.poll.return_value = None  # process is alive
    mock.stdin = MagicMock()
    response_lines = [json.dumps(r) + "\n" for r in responses]
    mock.stdout = MagicMock()
    mock.stdout.readline = MagicMock(side_effect=response_lines)
    return mock


def _discover_not_found() -> dict:
    return {"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found"}}


class TestChildProcess:
    def test_init(self) -> None:
        child = ChildProcess("test", ["python", "-m", "test"])
        assert child.name == "test"
        assert child._proc is None
        assert child.protocol_mode == "unknown"
        assert child.protocol_version is None
        assert child.last_error == ""

    @patch("milo._child.subprocess.Popen")
    def test_ensure_alive_spawns(self, mock_popen_cls: MagicMock) -> None:
        init_response = {"jsonrpc": "2.0", "id": 2, "result": {"protocolVersion": "2025-11-25"}}
        mock_proc = _make_mock_popen([_discover_not_found(), init_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        child.ensure_alive()

        mock_popen_cls.assert_called_once()
        popen_kwargs = mock_popen_cls.call_args.kwargs
        assert popen_kwargs["stdin"] is subprocess.PIPE
        assert popen_kwargs["stdout"] is subprocess.PIPE
        assert popen_kwargs["stderr"] is subprocess.PIPE
        assert popen_kwargs["text"] is True
        assert child._proc is mock_proc
        assert child._initialized is True
        assert child.protocol_mode == "legacy"
        assert child.protocol_version == "2025-11-25"

    @patch("milo._child.subprocess.Popen")
    def test_send_call(self, mock_popen_cls: MagicMock) -> None:
        init_response = {"jsonrpc": "2.0", "id": 2, "result": {"protocolVersion": "2025-11-25"}}
        call_response = {"jsonrpc": "2.0", "id": 3, "result": {"tools": [{"name": "greet"}]}}
        mock_proc = _make_mock_popen([_discover_not_found(), init_response, call_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        result = child.send_call("tools/list", {})

        assert result == {"tools": [{"name": "greet"}]}
        requests = [json.loads(call.args[0]) for call in mock_proc.stdin.write.call_args_list]
        initialize = next(request for request in requests if request.get("method") == "initialize")
        assert initialize["params"]["protocolVersion"] == "2025-11-25"
        assert initialize["params"]["capabilities"]["extensions"] == {
            MCP_APPS_EXTENSION_ID: {"mimeTypes": [MCP_APPS_MIME_TYPE]}
        }

    @patch("milo._child.subprocess.Popen")
    def test_legacy_only_version_error_falls_back_to_initialize(
        self, mock_popen_cls: MagicMock
    ) -> None:
        version_error = {
            "jsonrpc": "2.0",
            "id": 1,
            "error": {
                "code": -32022,
                "message": "Unsupported protocol version",
                "data": {"supported": ["2025-11-25"]},
            },
        }
        init_response = {
            "jsonrpc": "2.0",
            "id": 2,
            "result": {"protocolVersion": "2025-11-25"},
        }
        call_response = {"jsonrpc": "2.0", "id": 3, "result": {"tools": []}}
        mock_proc = _make_mock_popen([version_error, init_response, call_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        result = child.send_call("tools/list", {})

        assert result == {"tools": []}
        assert child.protocol_mode == "legacy"
        assert child.protocol_version == "2025-11-25"
        requests = [json.loads(call.args[0]) for call in mock_proc.stdin.write.call_args_list]
        initialize = next(request for request in requests if request.get("method") == "initialize")
        assert initialize["params"]["protocolVersion"] == "2025-11-25"

    @patch("milo._child.subprocess.Popen")
    def test_send_call_skips_progress_notifications(self, mock_popen_cls: MagicMock) -> None:
        init_response = {"jsonrpc": "2.0", "id": 2, "result": {"protocolVersion": "2025-11-25"}}
        progress = {
            "jsonrpc": "2.0",
            "method": "notifications/progress",
            "params": {"progressToken": "stream", "message": "halfway"},
        }
        call_response = {"jsonrpc": "2.0", "id": 3, "result": {"ok": True}}
        mock_proc = _make_mock_popen(
            [_discover_not_found(), init_response, progress, call_response]
        )
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        captured = io.StringIO()
        with patch("sys.stdout", captured):
            result = child.send_call("tools/call", {"name": "stream"})

        assert result == {"ok": True}
        assert captured.getvalue() == ""

    @patch("milo._child.subprocess.Popen")
    def test_send_call_relays_progress_with_client_token_zero(
        self, mock_popen_cls: MagicMock
    ) -> None:
        init_response = {"jsonrpc": "2.0", "id": 2, "result": {"protocolVersion": "2025-11-25"}}
        other = {
            "jsonrpc": "2.0",
            "method": "notifications/message",
            "params": {"data": "ignored"},
        }
        progress = {
            "jsonrpc": "2.0",
            "method": "notifications/progress",
            "params": {"progressToken": "add", "progress": 0, "message": "halfway"},
        }
        call_response = {"jsonrpc": "2.0", "id": 3, "result": {"ok": True}}
        mock_proc = _make_mock_popen(
            [_discover_not_found(), init_response, other, progress, call_response]
        )
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        captured = io.StringIO()
        with patch("sys.stdout", captured):
            result = child.send_call(
                "tools/call",
                {"name": "add", "arguments": {}, "_meta": {"progressToken": 0}},
            )

        assert result == {"ok": True}
        notes = [json.loads(line) for line in captured.getvalue().splitlines()]
        assert notes == [
            {
                "jsonrpc": "2.0",
                "method": "notifications/progress",
                "params": {"progressToken": 0, "progress": 0, "message": "halfway"},
            }
        ]
        assert type(notes[0]["params"]["progressToken"]) is int
        written = [json.loads(call.args[0]) for call in mock_proc.stdin.write.call_args_list]
        tool_call = next(request for request in written if request.get("method") == "tools/call")
        assert tool_call["params"]["_meta"]["progressToken"] == 0

    @patch("milo._child.subprocess.Popen")
    def test_fetch_tools(self, mock_popen_cls: MagicMock) -> None:
        init_response = {"jsonrpc": "2.0", "id": 2, "result": {"protocolVersion": "2025-11-25"}}
        tools_response = {"jsonrpc": "2.0", "id": 3, "result": {"tools": [{"name": "add"}]}}
        mock_proc = _make_mock_popen([_discover_not_found(), init_response, tools_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        tools = child.fetch_tools()

        assert tools == [{"name": "add"}]

    @patch("milo._child.subprocess.Popen")
    def test_send_call_to_stateless_child_includes_request_meta(
        self, mock_popen_cls: MagicMock
    ) -> None:
        discover_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"supportedVersions": ["2026-07-28"]},
        }
        call_response = {"jsonrpc": "2.0", "id": 2, "result": {"tools": []}}
        mock_proc = _make_mock_popen([discover_response, call_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        traceparent = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
        result = child.send_call("tools/list", {"_meta": {"traceparent": traceparent}})

        assert result == {"tools": []}
        assert child.protocol_mode == "stateless"
        assert child.protocol_version == "2026-07-28"
        written = [call.args[0] for call in mock_proc.stdin.write.call_args_list]
        request = json.loads(written[-1].strip())
        assert request["params"]["_meta"]["io.modelcontextprotocol/protocolVersion"] == "2026-07-28"
        assert request["params"]["_meta"]["io.modelcontextprotocol/clientCapabilities"][
            "extensions"
        ] == {MCP_APPS_EXTENSION_ID: {"mimeTypes": [MCP_APPS_MIME_TYPE]}}
        assert request["params"]["_meta"]["traceparent"] == traceparent

    @patch("milo._child.subprocess.Popen")
    def test_send_call_to_stateless_child_keeps_progress_token_zero(
        self, mock_popen_cls: MagicMock
    ) -> None:
        discover_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"supportedVersions": ["2026-07-28"]},
        }
        call_response = {"jsonrpc": "2.0", "id": 2, "result": {"ok": True}}
        mock_proc = _make_mock_popen([discover_response, call_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        result = child.send_call(
            "tools/call",
            {"name": "add", "arguments": {}, "_meta": {"progressToken": 0}},
        )

        assert result == {"ok": True}
        written = [call.args[0] for call in mock_proc.stdin.write.call_args_list]
        request = json.loads(written[-1].strip())
        meta = request["params"]["_meta"]
        assert meta["progressToken"] == 0
        assert type(meta["progressToken"]) is int
        assert meta["io.modelcontextprotocol/protocolVersion"] == "2026-07-28"

    @patch("milo._child.subprocess.Popen")
    def test_send_call_records_child_error(self, mock_popen_cls: MagicMock) -> None:
        init_response = {"jsonrpc": "2.0", "id": 2, "result": {"protocolVersion": "2025-11-25"}}
        call_response = {
            "jsonrpc": "2.0",
            "id": 3,
            "error": {"code": -32601, "message": "Unknown tool"},
        }
        mock_proc = _make_mock_popen([_discover_not_found(), init_response, call_response])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["python", "-m", "test"])
        result = child.send_call("tools/call", {"name": "missing"})

        assert result["error"] == {"code": -32601, "message": "Unknown tool"}
        assert child.last_error == "-32601: Unknown tool"

    def test_is_idle_initially_false(self) -> None:
        child = ChildProcess("test", ["cmd"], idle_timeout=300.0)
        assert child.is_idle() is False

    def test_is_idle_after_timeout(self) -> None:
        child = ChildProcess("test", ["cmd"], idle_timeout=0.0)
        assert child.is_idle() is True

    @patch("milo._child.subprocess.Popen")
    def test_kill(self, mock_popen_cls: MagicMock) -> None:
        mock_proc = MagicMock()
        mock_proc.poll.return_value = None
        mock_proc.stdin = MagicMock()
        mock_proc.stdout = MagicMock()
        discover_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"supportedVersions": ["2026-07-28"]},
        }
        mock_proc.stdout.readline = MagicMock(return_value=json.dumps(discover_response) + "\n")
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["cmd"])
        child.ensure_alive()
        child.kill()

        mock_proc.terminate.assert_called_once()
        assert child._proc is None

    @patch("milo._child.subprocess.Popen")
    def test_auto_reconnect_on_dead_process(self, mock_popen_cls: MagicMock) -> None:
        init_resp = {"jsonrpc": "2.0", "id": 2, "result": {}}
        call_resp = {"jsonrpc": "2.0", "id": 3, "result": {"ok": True}}

        mock_proc1 = _make_mock_popen([_discover_not_found(), init_resp])
        mock_proc2 = _make_mock_popen([_discover_not_found(), init_resp, call_resp])

        mock_popen_cls.side_effect = [mock_proc1, mock_proc2]

        child = ChildProcess("test", ["cmd"])
        child.ensure_alive()

        # Simulate process death
        mock_proc1.poll.return_value = 1

        result = child.send_call("test", {})
        assert result == {"ok": True}
        assert mock_popen_cls.call_count == 2


class TestRequestTimeout:
    def test_default_request_timeout(self) -> None:
        child = ChildProcess("test", ["cmd"])
        assert child.request_timeout == 30.0

    def test_custom_request_timeout(self) -> None:
        child = ChildProcess("test", ["cmd"], request_timeout=10.0)
        assert child.request_timeout == 10.0

    @patch("milo._child.subprocess.Popen")
    def test_per_call_timeout_override(self, mock_popen_cls: MagicMock) -> None:
        """Per-call timeout is passed through to _read_line."""
        init_resp = {"jsonrpc": "2.0", "id": 2, "result": {}}
        call_resp = {"jsonrpc": "2.0", "id": 3, "result": {"ok": True}}
        mock_proc = _make_mock_popen([_discover_not_found(), init_resp, call_resp])
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["cmd"], request_timeout=30.0)
        # Use a per-call timeout — should still work since mock responds instantly
        result = child.send_call("test", {}, timeout=5.0)
        assert result == {"ok": True}

    def test_timeout_and_disconnect_have_distinct_repair_data(self) -> None:
        child = ChildProcess("weather", ["cmd"])
        with patch.object(child, "_read_line", return_value=None):
            timeout = child._read_response(1, timeout=1.0)
        assert timeout["error"]["data"] == {
            "reason": "child_timeout",
            "child": "weather",
        }

        with patch.object(child, "_read_line", return_value=""):
            disconnected = child._read_response(1, timeout=1.0)
        assert disconnected["error"]["data"] == {
            "reason": "child_disconnected",
            "child": "weather",
        }

    def test_child_parse_error_has_repair_data(self) -> None:
        child = ChildProcess("weather", ["cmd"])
        with patch.object(child, "_read_line", return_value="not-json"):
            result = child._read_response(1, timeout=1.0)
        assert result["error"]["code"] == -32700
        assert result["error"]["data"] == {
            "reason": "child_parse_error",
            "child": "weather",
        }


class TestGracefulKill:
    @patch("milo._child.subprocess.Popen")
    def test_graceful_kill_sends_sigterm_first(self, mock_popen_cls: MagicMock) -> None:
        """_graceful_kill sends SIGTERM and waits before escalating."""
        mock_proc = MagicMock()
        mock_proc.poll.return_value = None
        mock_proc.stdin = MagicMock()
        mock_proc.stdout = MagicMock()
        discover_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"supportedVersions": ["2026-07-28"]},
        }
        mock_proc.stdout.readline = MagicMock(return_value=json.dumps(discover_response) + "\n")
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["cmd"])
        child.ensure_alive()
        child.kill()

        # SIGTERM sent via terminate()
        mock_proc.terminate.assert_called_once()
        # wait() called with grace period
        mock_proc.wait.assert_called_once_with(timeout=5)
        # kill() NOT called because wait() succeeded (no TimeoutExpired)
        mock_proc.kill.assert_not_called()
        assert child._proc is None

    @patch("milo._child.subprocess.Popen")
    def test_graceful_kill_escalates_to_sigkill(self, mock_popen_cls: MagicMock) -> None:
        """If SIGTERM grace period expires, escalate to SIGKILL."""
        mock_proc = MagicMock()
        mock_proc.poll.return_value = None
        mock_proc.stdin = MagicMock()
        mock_proc.stdout = MagicMock()
        discover_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"supportedVersions": ["2026-07-28"]},
        }
        mock_proc.stdout.readline = MagicMock(return_value=json.dumps(discover_response) + "\n")
        # Simulate: terminate works but wait times out
        mock_proc.wait.side_effect = subprocess.TimeoutExpired(cmd="test", timeout=5)
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["cmd"])
        child.ensure_alive()
        child.kill()

        mock_proc.terminate.assert_called_once()
        mock_proc.kill.assert_called_once()
        assert child._proc is None

    @patch("milo._child.subprocess.Popen")
    def test_graceful_kill_handles_already_dead(self, mock_popen_cls: MagicMock) -> None:
        """If process already exited, _graceful_kill handles ProcessLookupError."""
        mock_proc = MagicMock()
        mock_proc.poll.return_value = None
        mock_proc.stdin = MagicMock()
        mock_proc.stdout = MagicMock()
        discover_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"supportedVersions": ["2026-07-28"]},
        }
        mock_proc.stdout.readline = MagicMock(return_value=json.dumps(discover_response) + "\n")
        mock_proc.terminate.side_effect = ProcessLookupError
        mock_popen_cls.return_value = mock_proc

        child = ChildProcess("test", ["cmd"])
        child.ensure_alive()
        child.kill()  # Should not raise

        assert child._proc is None

    @patch("milo._child.subprocess.Popen")
    def test_graceful_kill_on_noop_when_no_proc(self, mock_popen_cls: MagicMock) -> None:
        """_graceful_kill is a no-op when _proc is None."""
        child = ChildProcess("test", ["cmd"])
        assert child._proc is None
        child.kill()  # Should not raise
        assert child._proc is None


def test_child_module_alias() -> None:
    """Public and legacy imports are one module."""
    import milo._child as legacy
    import milo.child as public

    assert legacy is public
    assert legacy.ChildProcess is public.ChildProcess
