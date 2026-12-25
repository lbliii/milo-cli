#!/usr/bin/env python3
"""Deterministic persona checks for the verify-milo-cli skill.

Usage (from the milo-cli repo root, after
uv sync --group dev --extra http --python 3.14t):

    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py cliuser
    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author
    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security
    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream \
        --chirp /Users/lbeezr/Developer/chirp --furatena /Users/lbeezr/Developer/furatena \
        --pounce /Users/lbeezr/Developer/pounce --elbysodic /Users/lbeezr/Developer/elbysodic

Each run writes evidence to .verify-artifacts/<persona>/<run-id>/ (report.json,
report.md, server logs, command output) and exits non-zero if any check fails.
The only server started here is the scaffold's MCP Streamable HTTP server, bound
to 127.0.0.1 on one of the ports 8775, 8776, 8786 (port 8140 is never used), and
only processes started by this script are stopped, by their recorded PID.
Temporary fixture directories and downstream worktrees are removed in finally
blocks; evidence stays.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import http.client
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PYTHON = REPO / ".venv" / "bin" / "python"
MILO = REPO / ".venv" / "bin" / "milo"
SRC = REPO / "src"
UV = shutil.which("uv") or "/opt/homebrew/bin/uv"
GIT = shutil.which("git") or "/usr/bin/git"
HOST = "127.0.0.1"
ALLOWED_PORTS = (8775, 8776, 8786)
FORBIDDEN_PORTS = {8140}
MODERN = "2026-07-28"
META = {
    "_meta": {
        "io.modelcontextprotocol/protocolVersion": MODERN,
        "io.modelcontextprotocol/clientInfo": {"name": "verify-milo-cli", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
}


class Report:
    def __init__(self, persona: str, out: Path) -> None:
        self.persona = persona
        self.out = out
        self.checks: list[dict] = []
        self.notes: list[str] = []
        out.mkdir(parents=True, exist_ok=True)

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.checks.append({"name": name, "ok": bool(ok), "detail": detail})
        sys.stdout.write(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}\n")
        sys.stdout.flush()
        return bool(ok)

    def save(self, name: str, text: str) -> None:
        (self.out / name).write_text(text)

    def finish(self, sha: str) -> int:
        failed = [c for c in self.checks if not c["ok"]]
        data = {
            "persona": self.persona,
            "commit": sha,
            "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "passed": len(self.checks) - len(failed),
            "failed": len(failed),
            "checks": self.checks,
            "notes": self.notes,
        }
        (self.out / "report.json").write_text(json.dumps(data, indent=2) + "\n")
        lines = [
            f"# verify-milo-cli: {self.persona}",
            "",
            f"- commit: {sha}",
            f"- result: {'PASS' if not failed else 'FAIL'} "
            f"({data['passed']} passed, {data['failed']} failed)",
            "",
            "| Check | Result | Detail |",
            "|---|---|---|",
        ]
        for c in self.checks:
            detail = c["detail"].replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {c['name']} | {'PASS' if c['ok'] else 'FAIL'} | {detail} |")
        if self.notes:
            lines += ["", "## Notes", ""] + [f"- {n}" for n in self.notes]
        (self.out / "report.md").write_text("\n".join(lines) + "\n")
        sys.stdout.write(f"evidence: {self.out}\n")
        return 1 if failed else 0


def git_sha() -> str:
    return subprocess.run(
        [GIT, "rev-parse", "--short", "HEAD"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def snippet(text: str, n: int = 220) -> str:
    return " ".join(text.split())[:n]


class TempDir:
    """Temporary directory removed on exit, including on errors."""

    def __init__(self, prefix: str) -> None:
        self.prefix = prefix
        self.path = Path(".")

    def __enter__(self) -> Path:
        self.path = Path(tempfile.mkdtemp(prefix=self.prefix))
        return self.path

    def __exit__(self, *exc: object) -> None:
        shutil.rmtree(self.path, ignore_errors=True)


def env_base() -> dict[str, str]:
    env = dict(os.environ, PYTHON_GIL="0", NO_COLOR="1", PYTHONUNBUFFERED="1")
    env.pop("VIRTUAL_ENV", None)
    return env


def port_listening(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def pick_port(preferred: int) -> int:
    order = [preferred] + [p for p in ALLOWED_PORTS if p != preferred]
    for port in order:
        if port in FORBIDDEN_PORTS or port not in ALLOWED_PORTS:
            continue
        if not port_listening(port):
            return port
    raise RuntimeError(f"none of the allowed ports {ALLOWED_PORTS} is free")


class Server:
    """A subprocess started by this script and stopped only by its own PID."""

    def __init__(
        self,
        cmd: list[str],
        cwd: Path,
        port: int,
        log: Path,
        env: dict[str, str] | None = None,
    ) -> None:
        if port in FORBIDDEN_PORTS or port not in ALLOWED_PORTS:
            raise ValueError(f"port {port} is not allowed")
        self.cmd = cmd
        self.cwd = cwd
        self.port = port
        self.log = log
        self.env = env or env_base()
        self.proc: subprocess.Popen[bytes] | None = None
        self.exit_code: int | None = None
        self.stop_seconds = 0.0
        self.signalled = False

    @property
    def pid(self) -> int:
        if self.proc is None:
            raise RuntimeError("server not started")
        return self.proc.pid

    def start(self, timeout: float = 60.0) -> bool:
        self._fh = self.log.open("wb")
        self.proc = subprocess.Popen(
            self.cmd,
            cwd=self.cwd,
            env=self.env,
            stdout=self._fh,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                return False
            if port_listening(self.port):
                return True
            time.sleep(0.2)
        return False

    def log_text(self) -> str:
        try:
            return self.log.read_text(errors="replace")
        except OSError:
            return ""

    def stop(self, timeout: float = 20.0) -> None:
        if self.proc is None:
            return
        t0 = time.time()
        if self.proc.poll() is None and not self.signalled:
            self.proc.send_signal(signal.SIGTERM)
            self.signalled = True
        if self.proc.poll() is None:
            try:
                self.proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)
        self.exit_code = self.proc.returncode
        self.stop_seconds = time.time() - t0
        self._fh.close()
        deadline = time.time() + 5
        while port_listening(self.port) and time.time() < deadline:
            time.sleep(0.1)

    def gone(self) -> bool:
        return (
            self.proc is not None and self.proc.poll() is not None and not port_listening(self.port)
        )

    def __enter__(self) -> Server:
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()


# ------------------------------------------------------------------- utilities
def run(
    cmd: list[str],
    cwd: Path,
    *,
    stdin: str | None = None,
    timeout: float = 120.0,
    log: Path | None = None,
) -> tuple[int, str, str]:
    env = env_base()
    env["PYTHONPATH"] = str(SRC)
    try:
        p = subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code = -9
        out = (
            (e.stdout or b"").decode(errors="replace")
            if isinstance(e.stdout, bytes)
            else (e.stdout or "")
        )
        err = "timeout"
    if log is not None:
        log.write_text(f"$ {' '.join(cmd)}\nexit {code}\n--- stdout\n{out}\n--- stderr\n{err}")
    return code, out, err


def cli(app: Path, *args: str) -> tuple[int, str, str]:
    return run([str(PYTHON), str(app), *args], app.parent)


def milo(*args: str, cwd: Path) -> tuple[int, str, str]:
    return run([str(MILO), *args], cwd)


def rpc(id_: int, method: str, params: dict | None = None) -> str:
    msg: dict = {"jsonrpc": "2.0", "id": id_, "method": method}
    if params is not None:
        msg["params"] = params
    return json.dumps(msg)


INIT = rpc(
    1,
    "initialize",
    {
        "protocolVersion": "2025-11-25",
        "capabilities": {},
        "clientInfo": {"name": "verify-milo-cli", "version": "1"},
    },
)


def stdio(app: Path, lines: list[str]) -> tuple[int, list[dict], str]:
    stdin = "\n".join(lines) + "\n"
    code, out, err = run([str(PYTHON), str(app), "--mcp"], app.parent, stdin=stdin, timeout=60)
    msgs = []
    for line in out.splitlines():
        if line.strip():
            try:
                msgs.append(json.loads(line))
            except json.JSONDecodeError:
                msgs.append({"_nonjson": line})
    return code, msgs, err


def by_id(msgs: list[dict], id_: int | None) -> dict:
    for m in msgs:
        if m.get("id") == id_:
            return m
    return {}


def text_of(msg: dict) -> str:
    content = msg.get("result", {}).get("content", [])
    return " ".join(c.get("text", "") for c in content if isinstance(c, dict))


def http_rpc(
    port: int,
    body: bytes | str | dict,
    *,
    method: str | None = None,
    name: str | None = None,
    extra: dict[str, str] | None = None,
    drop: tuple[str, ...] = (),
    verb: str = "POST",
) -> tuple[int, dict]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": MODERN,
    }
    if method:
        headers["Mcp-Method"] = method
    if name:
        headers["Mcp-Name"] = name
    headers.update(extra or {})
    for h in drop:
        headers.pop(h, None)
    data = (
        body
        if isinstance(body, bytes)
        else (body if isinstance(body, str) else json.dumps(body)).encode()
    )
    req = urllib.request.Request(
        f"http://{HOST}:{port}/mcp", data=data, headers=headers, method=verb
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
            raw, status = resp.read(), resp.status
    except urllib.error.HTTPError as e:
        raw, status = e.read(), e.code
    except (OSError, http.client.HTTPException) as e:
        return 0, {"_error": str(e)}
    try:
        return status, json.loads(raw)
    except json.JSONDecodeError, UnicodeDecodeError:
        return status, {"_raw": raw[:300].decode(errors="replace")}


def big_body(port: int, data: bytes) -> tuple[int, dict]:
    """Send a large body and read the early 413 even if the server stops reading."""
    conn = http.client.HTTPConnection(HOST, port, timeout=20)
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": MODERN,
        "Mcp-Method": "tools/call",
        "Mcp-Name": "greet",
        "Content-Length": str(len(data)),
    }
    try:
        conn.putrequest("POST", "/mcp", skip_accept_encoding=True)
        for k, v in headers.items():
            conn.putheader(k, v)
        conn.endheaders()
        with contextlib.suppress(OSError):
            conn.send(data)
        resp = conn.getresponse()
        raw = resp.read()
        try:
            return resp.status, json.loads(raw)
        except json.JSONDecodeError, UnicodeDecodeError:
            return resp.status, {"_raw": raw[:200].decode(errors="replace")}
    except (OSError, http.client.HTTPException) as e:
        return 0, {"_error": str(e)}
    finally:
        conn.close()


def modern(id_: int, method: str, params: dict | None = None) -> dict:
    p = dict(META)
    p.update(params or {})
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": p}


def scaffold(tmp: Path, name: str = "hello_milo") -> Path:
    code, _, err = milo("new", name, cwd=tmp)
    if code != 0:
        raise RuntimeError(f"milo new failed: {err}")
    return tmp / name / "app.py"


def start_http(rep: Report, app: Path, preferred: int) -> Server:
    port = pick_port(preferred)
    srv = Server(
        [str(PYTHON), str(app), "--mcp-http", "--host", HOST, "--port", str(port)],
        app.parent,
        port,
        rep.out / f"mcp-http-{port}.log",
    )
    ok = srv.start()
    rep.check(
        f"MCP HTTP server starts on {HOST}:{port}",
        ok,
        snippet(srv.log_text()[-300:]) if not ok else f"pid {srv.pid}",
    )
    return srv


def stop_http(rep: Report, srv: Server, label: str) -> None:
    srv.stop()
    rep.check(
        f"{label}: MCP HTTP server stopped and port {srv.port} released",
        srv.gone(),
        f"exit {srv.exit_code}",
    )


def pytest_run(paths: list[str], log: Path) -> tuple[int, str]:
    env = env_base()
    env["PYTHONPATH"] = str(SRC)
    p = subprocess.run(
        [str(PYTHON), "-m", "pytest", "-p", "no:cacheprovider", "-ra", *paths],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=1800,
        check=False,
    )
    log.write_text(p.stdout + p.stderr)
    summary = f"exit {p.returncode}"
    for line in reversed(p.stdout.splitlines()):
        if " passed" in line or " failed" in line or " error" in line:
            summary = line.strip("= ")
            break
    return p.returncode, summary


def existing(paths: list[str]) -> list[str]:
    return [p for p in paths if (REPO / p).exists()]


# ------------------------------------------------------------------ CLI end user
def persona_cliuser(rep: Report) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="milo-cliuser-"))
    try:
        code, out, _ = milo("--version", cwd=tmp)
        rep.check(
            "milo --version prints the version", code == 0 and out.startswith("milo "), snippet(out)
        )
        code, out, _ = milo("--help", cwd=tmp)
        rep.check(
            "milo --help lists new, verify, dev, components, replay",
            code == 0 and all(c in out for c in ("new", "verify", "dev", "components", "replay")),
            snippet(out),
        )
        app = scaffold(tmp)
        proj = app.parent
        rep.check(
            "milo new hello_milo creates app.py, README.md, conftest.py, tests/",
            all((proj / f).exists() for f in ("app.py", "README.md", "conftest.py", "tests")),
            ", ".join(sorted(p.name for p in proj.iterdir())),
        )
        code, _, _ = milo("new", "hello_milo", cwd=tmp)
        rep.check("milo new refuses to overwrite an existing project", code != 0, f"exit {code}")
        code, out, _ = cli(app, "greet", "--name", "World")
        rep.check(
            "greet --name World prints Hello, World!",
            code == 0 and out.strip() == "Hello, World!",
            snippet(out),
        )
        code, out, _ = cli(app, "greet", "--name", "Ada", "--loud")
        rep.check(
            "greet --name Ada --loud prints HELLO, ADA!",
            code == 0 and out.strip() == "HELLO, ADA!",
            snippet(out),
        )
        code, out, _ = cli(app, "--help")
        rep.check(
            "app --help lists greet and --llms-txt/--mcp",
            code == 0 and "greet" in out and "--llms-txt" in out and "--mcp" in out,
            f"exit {code}",
        )
        for label, args in (
            ("missing required --name", ("greet",)),
            ("unknown flag --bogus", ("greet", "--name", "A", "--bogus")),
            ("unknown command", ("nosuch",)),
        ):
            code, _, err = cli(app, *args)
            rep.check(
                f"{label} exits 2 with a usage error",
                code == 2 and "usage" in err.lower(),
                f"exit {code}: {snippet(err, 120)}",
            )
        code, out, _ = cli(app, "--llms-txt")
        rep.check(
            "app --llms-txt lists greet and --name",
            code == 0 and "greet" in out and "--name" in out,
            snippet(out, 120),
        )
        for shell_name, marker in (("zsh", "#compdef"), ("bash", "complete")):
            code, out, _ = cli(app, "--completions", shell_name)
            rep.check(
                f"app --completions {shell_name} emits a completion script",
                code == 0 and marker in out,
                snippet(out, 80),
            )
        out_file = proj / "out.txt"
        out_file.write_text("one\n")
        code, _, err = cli(app, "-o", "out.txt", "greet", "--name", "A")
        rep.check(
            "-o refuses to overwrite an existing file without --force",
            code == 1 and out_file.read_text() == "one\n" and "--force" in err,
            f"exit {code}",
        )
        code, _, _ = cli(app, "-o", "out.txt", "--force", "greet", "--name", "B")
        rep.check(
            "-o --force overwrites the file",
            code == 0 and out_file.read_text().strip() == "Hello, B!",
            out_file.read_text().strip(),
        )
        code, _, _ = run(
            [str(PYTHON), "-m", "pytest", "-p", "no:cacheprovider", "-q"],
            proj,
            timeout=300,
            log=rep.out / "scaffold-tests.log",
        )
        rep.check("the scaffolded project's own tests pass", code == 0, f"exit {code}")
        code, _, _ = milo("components", "--json", cwd=tmp)
        rep.check("milo components --json exits 0", code == 0, f"exit {code}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rep.check("cliuser fixture directory cleaned up", not tmp.exists(), str(tmp))
    suites = existing(
        [
            "tests/test_scaffold.py",
            "tests/test_cli.py",
            "tests/test_help.py",
            "tests/test_completions.py",
            "tests/test_errors.py",
        ]
    )
    rc, summary = pytest_run(suites, rep.out / "pytest.log")
    rep.check(f"CLI suites pass ({', '.join(Path(s).name for s in suites)})", rc == 0, summary)


# ------------------------------------------------------- integrator / plugin author
def persona_author(rep: Report) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="milo-author-"))
    srv: Server | None = None
    try:
        app = scaffold(tmp)
        for label, target, extra in (
            ("scaffold", app, ["--transport", "both"]),
            ("examples/groups", REPO / "examples/groups/app.py", ["--transport", "both"]),
            ("examples/pluggable", REPO / "examples/pluggable/app.py", []),
            ("showcase/waypoint", REPO / "showcase/waypoint/app.py", ["--transport", "both"]),
        ):
            code, out, err = milo("verify", str(target), *extra, cwd=tmp)
            rep.save(f"verify-{label.replace('/', '-')}.txt", out + err)
            summary = next((line for line in reversed(out.splitlines()) if "passed" in line), "")
            rep.check(
                f"milo verify {label} {' '.join(extra)} passes",
                code == 0 and "0 failure" in summary,
                f"exit {code}: {summary.strip()}",
            )
        broken = tmp / "broken"
        broken.mkdir()
        (broken / "app.py").write_text("x = 1\n")
        code, out, _ = milo("verify", str(broken / "app.py"), cwd=tmp)
        rep.check(
            "milo verify fails (exit 1) when no CLI instance exists",
            code == 1 and "cli_located" in out,
            f"exit {code}",
        )
        code, _, _ = milo("verify", str(tmp / "missing" / "app.py"), cwd=tmp)
        rep.check("milo verify fails (exit 1) for a missing target", code == 1, f"exit {code}")

        groups = REPO / "examples/groups/app.py"
        for args, expect in (
            (("repo", "list", "--limit", "2"), "octocat/project-2"),
            (("r", "list", "--limit", "1"), "octocat/project-1"),
            (("repo", "settings", "show"), "default-branch"),
            (("repo", "cfg", "show"), "default-branch"),
            (("issue", "list", "--state", "closed"), "closed"),
        ):
            code, out, _ = cli(groups, *args)
            rep.check(
                f"groups example: {' '.join(args)} works",
                code == 0 and expect in out,
                snippet(out, 100),
            )
        plug = REPO / "examples/pluggable/app.py"
        code, out, err = cli(plug, "build")
        rep.check(
            "pluggable example: build runs plugin hooks",
            code == 0 and "[logger] Build complete!" in err + out,
            f"exit {code}",
        )
        code, out, _ = cli(plug, "hooks")
        rep.check(
            "pluggable example: hooks lists before_build, after_phase, build_complete",
            code == 0 and all(h in out for h in ("before_build", "after_phase", "build_complete")),
            snippet(out, 100),
        )

        code, msgs, err = stdio(
            app,
            [
                INIT,
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                rpc(2, "tools/list"),
                rpc(3, "tools/call", {"name": "greet", "arguments": {"name": "Mcp", "loud": True}}),
            ],
        )
        init = by_id(msgs, 1).get("result", {})
        rep.check(
            "MCP stdio: initialize returns a protocolVersion",
            code == 0 and bool(init.get("protocolVersion")),
            f"exit {code}, {init.get('protocolVersion')}",
        )
        tools = by_id(msgs, 2).get("result", {}).get("tools", [])
        greet = next((t for t in tools if t.get("name") == "greet"), {})
        rep.check(
            "MCP stdio: tools/list exposes greet with required name",
            greet.get("inputSchema", {}).get("required") == ["name"]
            and "loud" in greet.get("inputSchema", {}).get("properties", {}),
            snippet(json.dumps(greet), 160),
        )
        rep.check(
            "MCP stdio: tools/call greet loud returns HELLO, MCP!",
            text_of(by_id(msgs, 3)).strip() == "HELLO, MCP!",
            text_of(by_id(msgs, 3)),
        )
        rep.save("stdio.txt", json.dumps(msgs, indent=1) + "\n--- stderr\n" + err)

        srv = start_http(rep, app, 8775)
        if srv.proc is not None and port_listening(srv.port):
            status, msg = http_rpc(srv.port, modern(1, "server/discover"), method="server/discover")
            versions = msg.get("result", {}).get("supportedVersions", [])
            rep.check(
                "MCP HTTP: server/discover lists supported versions",
                status == 200 and MODERN in versions,
                f"{status} {versions}",
            )
            status, msg = http_rpc(srv.port, modern(2, "tools/list"), method="tools/list")
            names = [t.get("name") for t in msg.get("result", {}).get("tools", [])]
            rep.check(
                "MCP HTTP: tools/list returns greet",
                status == 200 and "greet" in names,
                f"{status} {names}",
            )
            status, msg = http_rpc(
                srv.port,
                modern(
                    3, "tools/call", {"name": "greet", "arguments": {"name": "Http", "loud": True}}
                ),
                method="tools/call",
                name="greet",
            )
            rep.check(
                "MCP HTTP: tools/call greet loud returns HELLO, HTTP!",
                status == 200 and text_of(msg).strip() == "HELLO, HTTP!",
                f"{status} {text_of(msg)}",
            )
            status, msg = http_rpc(srv.port, INIT)
            rep.notes.append(
                f"MCP HTTP legacy initialize without modern _meta: status {status}, {snippet(json.dumps(msg), 140)}"
            )
            status, msg = http_rpc(srv.port, b"", verb="GET")
            rep.notes.append(f"MCP HTTP GET /mcp: status {status}")
    finally:
        if srv is not None:
            stop_http(rep, srv, "author")
        shutil.rmtree(tmp, ignore_errors=True)
    rep.check("author fixture directory cleaned up", not tmp.exists(), str(tmp))
    suites = existing(
        [
            "tests/test_verify.py",
            "tests/test_schema_v2.py",
            "tests/test_groups.py",
            "tests/test_plugins.py",
            "tests/test_mcp_handler.py",
            "tests/test_mcp_transport.py",
            "tests/unit/test_mcp_http.py",
            "tests/test_command_defs.py",
        ]
    )
    rc, summary = pytest_run(suites, rep.out / "pytest.log")
    rep.check(f"author suites pass ({', '.join(Path(s).name for s in suites)})", rc == 0, summary)
    rep.notes.append(
        "Modern MCP HTTP requests need Content-Type application/json, Accept with application/json and text/event-stream, MCP-Protocol-Version matching _meta, Mcp-Method, and Mcp-Name for tools/call."
    )


# ---------------------------------------------------------------- security reviewer
def persona_security(rep: Report) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="milo-security-"))
    srv: Server | None = None
    try:
        parent = tmp / "parent"
        parent.mkdir()
        for bad in ("../escape", "a/b", str(tmp / "abs"), "..", ".hidden", "Upper"):
            code, _, err = milo("new", bad, cwd=parent)
            rep.check(
                f"milo new rejects project name {bad!r}",
                code != 0 and "Invalid project name" in err,
                f"exit {code}",
            )
        created = sorted(p.name for p in tmp.rglob("*") if p.is_dir() or p.is_file())
        rep.check(
            "rejected project names created nothing outside the target",
            created == ["parent"],
            ", ".join(created),
        )
        app = scaffold(parent)

        code, msgs, _ = stdio(
            app,
            [
                INIT,
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                "not json",
                rpc(4, "tools/call", {"name": "greet", "arguments": {"name": 5}}),
                rpc(5, "tools/call", {"name": "nosuch", "arguments": {}}),
                rpc(
                    6, "tools/call", {"name": "greet", "arguments": {"name": "<script>x</script>"}}
                ),
                rpc(7, "tools/list"),
            ],
        )
        parse = [m for m in msgs if m.get("error", {}).get("code") == -32700]
        rep.check(
            "MCP stdio: invalid JSON gets -32700 Parse error",
            bool(parse),
            snippet(json.dumps(parse[:1])),
        )
        wrong = by_id(msgs, 4).get("result", {})
        rep.check(
            "MCP stdio: wrong argument type is a tool error M-INP-006",
            wrong.get("isError") is True
            and wrong.get("errorData", {}).get("errorCode") == "M-INP-006",
            snippet(json.dumps(wrong), 160),
        )
        unknown = by_id(msgs, 5)
        rep.check(
            "MCP stdio: unknown tool is reported as an error",
            unknown.get("result", {}).get("isError") is True or "error" in unknown,
            snippet(json.dumps(unknown), 160),
        )
        rep.check(
            "MCP stdio: markup in an argument is returned as plain text",
            "<script>x</script>" in text_of(by_id(msgs, 6)),
            text_of(by_id(msgs, 6)),
        )
        rep.check(
            "MCP stdio: server keeps serving after bad input",
            bool(by_id(msgs, 7).get("result", {}).get("tools")),
            f"exit {code}",
        )
        rep.check(
            "MCP stdio: every stdout line is JSON-RPC",
            all("_nonjson" not in m for m in msgs),
            f"{len(msgs)} messages",
        )

        srv = start_http(rep, app, 8776)
        if srv.proc is not None and port_listening(srv.port):
            port = srv.port
            status, msg = http_rpc(
                port,
                modern(1, "tools/list"),
                method="tools/list",
                extra={"Origin": "http://evil.example"},
            )
            rep.check(
                "MCP HTTP: disallowed Origin is rejected with 403",
                status == 403 and msg.get("error", {}).get("message") == "Origin is not allowed",
                f"{status} {snippet(json.dumps(msg), 100)}",
            )
            status, msg = http_rpc(
                port,
                modern(1, "tools/list"),
                method="tools/list",
                extra={"Origin": f"http://{HOST}:{port}"},
            )
            rep.check(
                "MCP HTTP: same-origin loopback Origin is allowed", status == 200, f"{status}"
            )
            status, msg = http_rpc(
                port, modern(1, "tools/list"), method="tools/list", extra={"Origin": "null"}
            )
            rep.check(
                "MCP HTTP: Origin null is rejected",
                status in (400, 403),
                f"{status} {snippet(json.dumps(msg), 80)}",
            )
            status, msg = http_rpc(
                port,
                modern(1, "tools/list"),
                method="tools/list",
                extra={"Host": "evil.example", "Origin": f"http://{HOST}:{port}"},
            )
            rep.check(
                "MCP HTTP: non-loopback Host with a loopback Origin is rejected with 403 (DNS rebinding)",
                status == 403,
                f"{status} {snippet(json.dumps(msg), 80)}",
            )
            status, msg = http_rpc(
                port, modern(1, "tools/list"), method="tools/list", extra={"Host": "evil.example"}
            )
            rep.notes.append(
                f"MCP HTTP: Host evil.example without an Origin header: status {status} (the rebinding check in tests/unit/test_mcp_http.py pairs Host with Origin)."
            )
            status, _ = http_rpc(
                port,
                modern(1, "tools/list"),
                method="tools/list",
                extra={"Content-Type": "text/plain"},
            )
            rep.check(
                "MCP HTTP: wrong Content-Type is rejected with 415", status == 415, f"{status}"
            )
            status, _ = http_rpc(
                port, modern(1, "tools/list"), method="tools/list", drop=("Accept",)
            )
            rep.check("MCP HTTP: missing Accept is rejected with 406", status == 406, f"{status}")
            status, msg = http_rpc(
                port,
                modern(1, "tools/list"),
                method="tools/list",
                extra={"MCP-Protocol-Version": "2025-11-25"},
            )
            rep.check(
                "MCP HTTP: protocol version header mismatch is rejected with 400",
                status == 400 and msg.get("error", {}).get("code") == -32020,
                f"{status}",
            )
            status, msg = http_rpc(
                port,
                modern(1, "tools/call", {"name": "greet", "arguments": {"name": "A"}}),
                method="tools/call",
                name="other",
            )
            rep.check(
                "MCP HTTP: Mcp-Name that does not match the body is rejected",
                status == 400,
                f"{status} {snippet(json.dumps(msg), 100)}",
            )
            status, msg = http_rpc(port, b"not json", method="tools/list")
            rep.check(
                "MCP HTTP: invalid JSON gets 400 -32700",
                status == 400 and msg.get("error", {}).get("code") == -32700,
                f"{status}",
            )
            big = json.dumps(
                modern(2, "tools/call", {"name": "greet", "arguments": {"name": "x" * 3_000_000}})
            ).encode()
            status, msg = big_body(port, big)
            rep.check(
                "MCP HTTP: body over 1 MiB is rejected with 413",
                status == 413,
                f"{status} {snippet(json.dumps(msg), 80)}",
            )
            status, msg = http_rpc(
                port, json.dumps([modern(3, "tools/list")]).encode(), method="tools/list"
            )
            rep.notes.append(
                f"MCP HTTP batch array request: status {status}, {snippet(json.dumps(msg), 120)}"
            )
            status, msg = http_rpc(port, modern(4, "tools/list"), method="tools/list")
            rep.check(
                "MCP HTTP: server still serves valid requests afterwards",
                status == 200 and bool(msg.get("result", {}).get("tools")),
                f"{status}",
            )
            listeners = subprocess.run(
                ["/usr/sbin/lsof", "-nP", "-a", "-p", str(srv.pid), "-iTCP", "-sTCP:LISTEN"],
                capture_output=True,
                text=True,
                check=False,
            ).stdout
            rep.check(
                "MCP HTTP: server listens only on 127.0.0.1",
                f"{HOST}:{port}" in listeners and "*:" not in listeners,
                snippet(listeners, 200),
            )
    finally:
        if srv is not None:
            stop_http(rep, srv, "security")
        shutil.rmtree(tmp, ignore_errors=True)
    rep.check("security fixture directory cleaned up", not tmp.exists(), str(tmp))
    suites = existing(
        [
            "tests/unit/test_mcp_http.py",
            "tests/test_gateway.py",
            "tests/test_scaffold.py",
            "tests/test_errors.py",
            "tests/conformance/test_mcp_2026_conformance.py",
            "tests/unit/test_mcp_2026_conformance.py",
            "tests/test_jsonrpc.py",
        ]
    )
    rc, summary = pytest_run(suites, rep.out / "pytest.log")
    rep.check(f"security suites pass ({', '.join(Path(s).name for s in suites)})", rc == 0, summary)


# ------------------------------------------------------------------- downstream
def default_ref(repo: Path) -> str:
    for ref in ("upstream/main", "origin/main", "origin/master"):
        p = subprocess.run(
            [GIT, "-C", str(repo), "rev-parse", "--verify", "--short", ref],
            capture_output=True,
            text=True,
            check=False,
        )
        if p.returncode == 0:
            return ref
    raise RuntimeError(f"no upstream/main, origin/main, or origin/master in {repo}")


def prepare_worktree(rep: Report, name: str, repo: Path, tmp: Path) -> tuple[Path | None, bool]:
    wt = tmp / name
    ref = default_ref(repo)
    sha = subprocess.run(
        [GIT, "-C", str(repo), "rev-parse", "--short", ref],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    p = subprocess.run(
        [GIT, "-C", str(repo), "worktree", "add", "--detach", str(wt), ref],
        capture_output=True,
        text=True,
        check=False,
    )
    added = p.returncode == 0
    if not rep.check(
        f"{name}: temporary worktree of {ref} ({sha}) created", added, snippet(p.stderr, 200)
    ):
        return None, added
    env = env_base()
    p = subprocess.run(
        [UV, "sync", "--group", "dev", "--python", "3.14t"],
        cwd=wt,
        env=env,
        capture_output=True,
        text=True,
        timeout=900,
        check=False,
    )
    if p.returncode != 0:
        rep.check(f"{name}: uv sync --group dev", False, snippet(p.stderr, 300))
        return None, added
    p = subprocess.run(
        [UV, "pip", "install", "--python", ".venv/bin/python", "--no-deps", "-e", str(REPO)],
        cwd=wt,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    if p.returncode != 0:
        rep.check(f"{name}: install this milo-cli checkout", False, snippet(p.stderr, 300))
        return None, added
    env2 = env_base()
    env2.pop("PYTHONPATH", None)
    p = subprocess.run(
        [
            ".venv/bin/python",
            "-c",
            "import milo, sys; from importlib.metadata import version; print(milo.__file__, version('milo-cli'), sys._is_gil_enabled())",
        ],
        cwd=wt,
        env=env2,
        capture_output=True,
        text=True,
        check=False,
    )
    rep.check(
        f"{name}: environment imports milo from this checkout with the GIL off",
        str(REPO) in p.stdout and "False" in p.stdout,
        p.stdout.strip() or snippet(p.stderr),
    )
    return wt, added


def cleanup_worktree(repo: Path, tmp: Path, wt: Path, added: bool) -> None:
    if added:
        subprocess.run(
            [GIT, "-C", str(repo), "worktree", "remove", "--force", str(wt)],
            capture_output=True,
            check=False,
        )
    shutil.rmtree(tmp, ignore_errors=True)
    subprocess.run([GIT, "-C", str(repo), "worktree", "prune"], capture_output=True, check=False)


def in_wt(
    wt: Path, cmd: list[str], stdin: str | None = None, cwd: Path | None = None
) -> tuple[int, str, str]:
    env = env_base()
    env.pop("PYTHONPATH", None)
    try:
        p = subprocess.run(
            [str(wt / cmd[0]), *cmd[1:]],
            cwd=cwd or wt,
            env=env,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return -9, "", "timeout"
    return p.returncode, p.stdout, p.stderr


def check_cli(rep: Report, wt: Path, name: str, exe: str, llms: bool = True) -> None:
    code, out, err = in_wt(wt, [exe, "--help"])
    rep.save(f"{name}-help.txt", out + err)
    rep.check(
        f"{name}: {exe} --help exits 0",
        code == 0 and len(out) > 50,
        f"exit {code}: {snippet(out + err, 100)}",
    )
    if llms:
        code, out, err = in_wt(wt, [exe, "--llms-txt"])
        rep.save(f"{name}-llms.txt", out + err)
        rep.check(
            f"{name}: {exe} --llms-txt lists commands",
            code == 0 and "## Commands" in out,
            f"exit {code}: {snippet(out + err, 100)}",
        )
    code, out, _ = in_wt(wt, [exe, "--mcp"], stdin=INIT + "\n" + rpc(2, "tools/list") + "\n")
    if code == 0 and out.strip().startswith("{"):
        msgs = []
        for line in out.splitlines():
            with contextlib.suppress(json.JSONDecodeError):
                msgs.append(json.loads(line))
        tools = by_id(msgs, 2).get("result", {}).get("tools", [])
        if name == "elbysodic":
            # Elbysodic origin/main declares HUMAN_COMMAND_SURFACES = ("cli", "llms"), so its MCP tool list is empty by design.
            rep.check(
                f"{name}: {exe} --mcp answers initialize and tools/list",
                bool(by_id(msgs, 1).get("result"))
                and isinstance(by_id(msgs, 2).get("result", {}).get("tools"), list),
                f"{len(tools)} tools (commands are limited to the cli and llms surfaces)",
            )
        else:
            rep.check(
                f"{name}: {exe} --mcp answers initialize and tools/list",
                bool(by_id(msgs, 1).get("result")) and bool(tools),
                f"{len(tools)} tools",
            )
    else:
        rep.notes.append(
            f"{name}: {exe} --mcp did not answer stdio JSON-RPC (exit {code}); not a Milo --mcp flag on this CLI."
        )


DOWNSTREAM = {
    "chirp": (".venv/bin/chirp", True),
    "pounce": (".venv/bin/pounce", True),
    "elbysodic": (".venv/bin/elbysodic", True),
}


def persona_downstream(rep: Report, repos: dict[str, Path | None]) -> None:
    for name in ("chirp", "pounce", "furatena", "elbysodic"):
        repo = repos.get(name)
        if repo is None:
            rep.notes.append(f"{name}: skipped (no --{name} checkout given).")
            continue
        tmp = Path(tempfile.mkdtemp(prefix=f"milo-downstream-{name}-"))
        added = False
        try:
            wt, added = prepare_worktree(rep, name, repo, tmp)
            if wt is None:
                continue
            if name == "furatena":
                site = tmp / "site"
                site.mkdir()
                code, out, err = in_wt(wt, [".venv/bin/fura", "mcp", "--describe"], cwd=site)
                rep.check(
                    "furatena: fura mcp --describe exits 0",
                    code == 0 and "MCP protocol" in out,
                    f"exit {code}: {snippet(out + err, 100)}",
                )
                stdin = (
                    INIT
                    + "\n"
                    + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
                    + "\n"
                    + rpc(2, "tools/list")
                    + "\n"
                )
                code, out, err = in_wt(wt, [".venv/bin/fura", "mcp"], stdin=stdin, cwd=site)
                msgs = []
                for line in out.splitlines():
                    with contextlib.suppress(json.JSONDecodeError):
                        msgs.append(json.loads(line))
                rep.save("furatena-mcp.txt", out + "\n--- stderr\n" + err)
                info = by_id(msgs, 1).get("result", {}).get("serverInfo", {})
                tools = by_id(msgs, 2).get("result", {}).get("tools", [])
                rep.check(
                    "furatena: fura mcp stdio initialize returns furatena-catalog",
                    info.get("name") == "furatena-catalog",
                    snippet(json.dumps(info), 120),
                )
                rep.check(
                    "furatena: fura mcp stdio tools/list returns catalog tools",
                    len(tools) > 0 and "semantic_search" in [t.get("name") for t in tools],
                    f"{len(tools)} tools",
                )
            else:
                exe, llms = DOWNSTREAM[name]
                check_cli(rep, wt, name, exe, llms)
                if name == "pounce":
                    code, out, _ = in_wt(wt, [exe, "config", "schema"])
                    ok = False
                    try:
                        ok = json.loads(out).get("title") == "ServerConfig"
                    except json.JSONDecodeError:
                        ok = False
                    rep.check(
                        "pounce: pounce config schema prints the ServerConfig JSON schema",
                        code == 0 and ok,
                        f"exit {code}",
                    )
        finally:
            cleanup_worktree(repo, tmp, tmp / name, added)
        rep.check(f"{name}: temporary worktree cleaned up", not tmp.exists(), str(tmp))
    suites = existing(
        [
            "tests/test_chirp_adoption_contract.py",
            "tests/integration/test_chirp_downstream_canary.py",
            "tests/integration/test_furatena_downstream_canary.py",
            "tests/unit/test_pounce_canary_contract.py",
        ]
    )
    rc, summary = pytest_run(suites, rep.out / "pytest.log")
    rep.check(
        f"downstream contract suites pass ({', '.join(Path(s).name for s in suites)})",
        rc == 0,
        summary,
    )
    rep.notes.append(
        "Dependents found in ~/Developer pyproject files on 2026-12-24: chirp (upstream/main milo-cli>=0.4.1,<0.6), furatena (origin/main milo-cli>=0.5.1), pounce (origin/main milo-cli>=0.4.0), elbysodic (origin/main milo-cli>=0.4.2), kida (dev-only milo-cli>=0.2.1), LbeezrPublisher (milo-cli==0.4.3)."
    )


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("persona", choices=["cliuser", "author", "security", "downstream"])
    for d in ("chirp", "furatena", "pounce", "elbysodic"):
        ap.add_argument(
            f"--{d}", type=Path, default=None, help=f"path to a {d} checkout (downstream only)"
        )
    ap.add_argument(
        "--run-id", default=dt.datetime.now(dt.UTC).astimezone().strftime("%Y%m%d-%H%M%S")
    )
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    out = args.out or REPO / ".verify-artifacts" / args.persona / args.run_id
    rep = Report(args.persona, out)
    try:
        if args.persona == "cliuser":
            persona_cliuser(rep)
        elif args.persona == "author":
            persona_author(rep)
        elif args.persona == "security":
            persona_security(rep)
        else:
            persona_downstream(
                rep, {d: getattr(args, d) for d in ("chirp", "furatena", "pounce", "elbysodic")}
            )
    except Exception as e:
        rep.check(
            "persona run completed without an internal error", False, f"{type(e).__name__}: {e}"
        )
    return rep.finish(git_sha())


if __name__ == "__main__":
    sys.exit(main())
