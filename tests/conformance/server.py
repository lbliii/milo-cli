"""Milo fixture for the official MCP conformance suite.

It implements the conformance scenarios that map onto Milo's public surface:
tools, static resources, and prompts. Run it through
scripts/run_mcp_conformance.sh, which serves it with CLI.asgi_app() and runs
the suite against the 2026-07-28 requirement set with
tests/conformance/expected-failures.yml as the documented baseline.
"""

from __future__ import annotations

import sys

from milo import CLI

cli = CLI(name="milo-conformance", description="Milo MCP conformance fixture", version="1.0")


@cli.command("test_simple_text", description="Return a fixed text response")
def test_simple_text() -> str:
    """Return the conformance suite's simple text payload."""
    return "This is a simple text response for testing."


@cli.command("test_error_handling", description="Always fail")
def test_error_handling() -> str:
    """Raise so the server reports a tool execution error."""
    raise RuntimeError("This tool intentionally returns an error for testing")


@cli.resource("test://static-text", name="static-text", description="Static text")
def static_text() -> str:
    return "This is the content of the static text resource."


@cli.prompt("test_simple_prompt", description="A prompt without arguments")
def simple_prompt() -> list[dict[str, object]]:
    return [
        {
            "role": "user",
            "content": {"type": "text", "text": "This is a simple prompt for testing."},
        }
    ]


@cli.prompt("test_prompt_with_arguments", description="A prompt with arguments")
def prompt_with_arguments(arg1: str, arg2: str) -> list[dict[str, object]]:
    return [
        {
            "role": "user",
            "content": {
                "type": "text",
                "text": f"Prompt with arguments: arg1='{arg1}', arg2='{arg2}'",
            },
        }
    ]


def main(argv: list[str] | None = None) -> None:
    from milo.mcp_http import run_mcp_http_server

    args = sys.argv[1:] if argv is None else argv
    port = int(args[0]) if args else 3001
    run_mcp_http_server(cli, port=port)


if __name__ == "__main__":
    main()
