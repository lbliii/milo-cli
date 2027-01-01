"""Regression tests for cached Context parameter names on command dispatch."""

from __future__ import annotations

import inspect
from concurrent.futures import ThreadPoolExecutor

import pytest

from milo import CLI, Context
from milo.command_defs import CommandDef
from milo.mcp import _call_tool


def _count_handler_signatures(monkeypatch: pytest.MonkeyPatch, handler: object) -> list[object]:
    """Record inspect.signature calls for *handler* during dispatch."""
    seen: list[object] = []
    real_signature = inspect.signature

    def tracking_signature(obj: object, *args: object, **kwargs: object) -> inspect.Signature:
        if obj is handler:
            seen.append(obj)
        return real_signature(obj, *args, **kwargs)

    monkeypatch.setattr(inspect, "signature", tracking_signature)
    import milo.commands as commands_mod

    monkeypatch.setattr(commands_mod.inspect, "signature", tracking_signature)
    return seen


def test_call_tool_does_not_reinspect_handler_signature(monkeypatch: pytest.MonkeyPatch) -> None:
    cli = CLI(name="cache", description="")

    @cli.command("who")
    def who(ctx: Context = None) -> dict[str, str]:
        return {"ctx": type(ctx).__name__}

    seen = _count_handler_signatures(monkeypatch, who)
    first = _call_tool(cli, {"name": "who", "arguments": {}})
    after_first = len(seen)
    second = _call_tool(cli, {"name": "who", "arguments": {}})

    assert first["structuredContent"] == {"ctx": "Context"}
    assert second["structuredContent"] == {"ctx": "Context"}
    assert after_first >= 1
    assert len(seen) == after_first


def test_ctx_name_injection_still_works_for_call_raw_and_mcp() -> None:
    cli = CLI(name="cache", description="")

    @cli.command("who")
    def who(name: str = "milo", ctx=None) -> dict[str, str]:
        return {"name": name, "ctx": type(ctx).__name__}

    assert cli.call_raw("who", name="ada") == {"name": "ada", "ctx": "Context"}
    mcp = _call_tool(cli, {"name": "who", "arguments": {"name": "ada"}})
    assert mcp["structuredContent"] == {"name": "ada", "ctx": "Context"}


def test_context_annotated_param_injection_still_works() -> None:
    cli = CLI(name="cache", description="")

    @cli.command("who")
    def who(name: str = "milo", context: Context = None) -> dict[str, str]:
        return {"name": name, "ctx": type(context).__name__}

    assert cli.call("who", name="ada") == {"name": "ada", "ctx": "Context"}
    mcp = _call_tool(cli, {"name": "who", "arguments": {"name": "ada"}})
    assert mcp["structuredContent"] == {"name": "ada", "ctx": "Context"}


def test_validation_still_rejects_unknown_and_missing_arguments() -> None:
    cli = CLI(name="cache", description="")

    @cli.command("greet")
    def greet(name: str, ctx: Context = None) -> str:
        return f"{type(ctx).__name__}:{name}"

    missing = _call_tool(cli, {"name": "greet", "arguments": {}})
    assert missing["isError"] is True
    assert missing["errorData"]["argument"] == "name"

    unknown = _call_tool(cli, {"name": "greet", "arguments": {"name": "ada", "extra": 1}})
    assert unknown["isError"] is True

    ok = _call_tool(cli, {"name": "greet", "arguments": {"name": "ada"}})
    assert ok["content"][0]["text"] == "Context:ada"


def test_reregistering_command_picks_up_new_context_params() -> None:
    cli = CLI(name="cache", description="")

    @cli.command("who")
    def who_v1(ctx: Context = None) -> dict[str, str]:
        return {"handler": "v1", "ctx": type(ctx).__name__}

    first = _call_tool(cli, {"name": "who", "arguments": {}})
    assert first["structuredContent"] == {"handler": "v1", "ctx": "Context"}

    @cli.command("who")
    def who_v2(context: Context = None) -> dict[str, str]:
        return {"handler": "v2", "ctx": type(context).__name__}

    second = _call_tool(cli, {"name": "who", "arguments": {}})
    assert second["structuredContent"] == {"handler": "v2", "ctx": "Context"}

    @cli.command("who")
    def who_v3() -> dict[str, str]:
        return {"handler": "v3"}

    third = _call_tool(cli, {"name": "who", "arguments": {}})
    assert third["structuredContent"] == {"handler": "v3"}


def test_unhashable_handler_still_injects_context() -> None:
    cli = CLI(name="cache", description="")

    class UnhashableHandler:
        __hash__ = None  # type: ignore[assignment]

        def __call__(self, name: str = "milo", ctx: Context = None) -> dict[str, str]:
            return {"name": name, "ctx": type(ctx).__name__}

    handler = UnhashableHandler()
    cli._commands["who"] = CommandDef(
        name="who",
        description="Unhashable handler",
        handler=handler,
        schema={
            "type": "object",
            "properties": {"name": {"type": "string", "default": "milo"}},
        },
    )

    assert cli._context_param_names(handler) == frozenset({"ctx"})
    assert cli.call_raw("who", name="ada") == {"name": "ada", "ctx": "Context"}
    mcp = _call_tool(cli, {"name": "who", "arguments": {"name": "ada"}})
    assert mcp["structuredContent"] == {"name": "ada", "ctx": "Context"}


def test_context_param_cache_survives_concurrent_call_tool() -> None:
    cli = CLI(name="cache", description="")

    @cli.command("who")
    def who(name: str = "milo", ctx: Context = None) -> dict[str, str]:
        return {"name": name, "ctx": type(ctx).__name__}

    def invoke(index: int) -> dict[str, str]:
        result = _call_tool(cli, {"name": "who", "arguments": {"name": f"user-{index}"}})
        return result["structuredContent"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(invoke, range(64)))

    assert results == [{"name": f"user-{index}", "ctx": "Context"} for index in range(64)]
