"""Offline imports, optional explicitly isolated local stdio discovery, partial AST fallback."""

import ast
import json
import os
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .core import loads


def extract(file):
    src = Path(file).read_bytes()
    result = []

    def add(n, line, kind):
        if isinstance(n, str):
            result.append(dict(name=n, line=line, syntax=kind))

    if Path(file).suffix == ".py":
        for fn in ast.walk(ast.parse(src)):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for d in fn.decorator_list:
                f = d.func if isinstance(d, ast.Call) else d
                if isinstance(f, ast.Attribute) and f.attr == "tool":
                    arg = None
                    if isinstance(d, ast.Call):
                        arg = next(
                            (x.value for x in d.keywords if x.arg == "name"),
                            d.args[0] if d.args else None,
                        )
                    if arg is None:
                        add(fn.name, d.lineno, "@mcp.tool")
                    elif isinstance(arg, ast.Constant):
                        add(arg.value, d.lineno, "@mcp.tool")
    else:
        import tree_sitter_typescript as ts
        from tree_sitter import Language, Parser

        root = Parser(Language(ts.language_typescript())).parse(src).root_node
        stack = [root]
        while stack:
            n = stack.pop()
            stack.extend(reversed(n.named_children))
            if n.type != "call_expression":
                continue
            f = n.child_by_field_name("function")
            a = n.child_by_field_name("arguments")
            if not f or not a or f.type != "member_expression" or not a.named_children:
                continue
            method = f.child_by_field_name("property")
            arg = a.named_children[0]
            if (
                method
                and method.text in (b"tool", b"registerTool")
                and arg.type == "string"
            ):
                add(
                    ast.literal_eval(arg.text.decode()),
                    arg.start_point.row + 1,
                    method.text.decode(),
                )
    return result


def pages(rpc):
    tools = []
    seen = set()
    param = {}
    while True:
        data = rpc("tools/list", param)
        if not isinstance(data.get("tools"), list):
            raise ValueError("missing tools")
        tools.extend(data["tools"])
        cur = data.get("nextCursor")
        if cur is None:
            break
        if not isinstance(cur, str) or not cur or cur in seen:
            raise ValueError("pagination incomplete")
        seen.add(cur)
        param = {"cursor": cur}
    return tools


def stdio(cmd, scope, timeout=12):
    """No automatic execution of repository commands. Only a user-supplied standalone program."""
    if not cmd:
        raise ValueError("no command")
    program = Path(shutil.which(cmd[0]) or cmd[0]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        env = {
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "HOME": tmp,
            "TMPDIR": tmp,
            "LANG": "C",
        }
        if sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").exists():
            # Only trusted, explicitly named bundles. No home, keychain, process exec or network.
            q = json.dumps
            roots = [
                "/System",
                "/usr",
                "/bin",
                "/private/etc",
                "/Library/Apple",
                "/opt/homebrew",
                str(
                    program.parent.parent
                    if program.parent.name == "bin"
                    else program.parent
                ),
                *[
                    str(Path(x).resolve().parent)
                    for x in cmd[1:]
                    if len(x) < 512
                    and Path(x).suffix in (".py", ".js", ".mjs", ".cjs")
                    and Path(x).is_file()
                ],
                str(Path(tmp).resolve()),
            ]
            policy = (
                "(version 1)(deny default)(allow process-info*)(allow process-exec (literal "
                + q(str(program))
                + "))(allow sysctl-read mach-lookup)(allow file-map-executable)(allow file-read* "
                + "".join("(subpath " + q(x) + ")" for x in roots)
                + ')(allow file-read-metadata)(allow file-read* (literal "/dev/null") (literal "/dev/urandom") (literal "/"))(allow file-write* (subpath '
                + q(str(Path(tmp).resolve()))
                + "))(deny network*)"
            )
            argv = ["/usr/bin/sandbox-exec", "-p", policy, str(program), *cmd[1:]]
        elif sys.platform.startswith("linux") and shutil.which("bwrap"):
            argv = [
                "bwrap",
                "--unshare-all",
                "--die-with-parent",
                "--new-session",
                "--proc",
                "/proc",
                "--dev",
                "/dev",
                "--tmpfs",
                "/tmp",
            ]
            for folder in dict.fromkeys(
                [
                    "/usr",
                    "/bin",
                    "/lib",
                    "/lib64",
                    str(
                        program.parent.parent
                        if program.parent.name == "bin"
                        else program.parent
                    ),
                    *[
                        str(Path(x).resolve().parent)
                        for x in cmd[1:]
                        if len(x) < 512
                        and Path(x).suffix in (".py", ".js", ".mjs", ".cjs")
                        and Path(x).is_file()
                    ],
                ]
            ):
                if Path(folder).exists():
                    argv += ["--ro-bind", folder, folder]
            argv += ["--chdir", "/tmp", str(program), *cmd[1:]]
        else:
            raise ValueError("no supported network sandbox")
        p = subprocess.Popen(
            argv,
            cwd=tmp,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            bufsize=0,
        )
        end = time.monotonic() + timeout
        sel = selectors.DefaultSelector()
        sel.register(p.stdout, selectors.EVENT_READ)
        buf = b""
        seq = 0

        def rpc(method, params, notify=False):
            nonlocal buf, seq
            seq += 1
            x = dict(jsonrpc="2.0", method=method, params=params)
            if not notify:
                x["id"] = seq
            p.stdin.write(json.dumps(x).encode() + b"\n")
            if notify:
                return
            while time.monotonic() < end:
                if b"\n" not in buf:
                    if not sel.select(max(0, end - time.monotonic())):
                        raise TimeoutError()
                    data = os.read(p.stdout.fileno(), 65536)
                    if not data:
                        raise EOFError()
                    buf += data
                    continue
                line, buf = buf.split(b"\n", 1)
                reply = loads(line)
                if reply.get("id") == seq:
                    if "error" in reply:
                        raise ValueError("RPC error")
                    return reply["result"]
            raise TimeoutError()

        try:
            a = rpc(
                "initialize",
                dict(
                    protocolVersion="2025-11-25",
                    capabilities={},
                    clientInfo={"name": "mcp-upgrade-gate", "version": "0.1.0"},
                ),
            )
            rpc("notifications/initialized", {}, True)
            tools = pages(rpc)
            if not tools:
                raise ValueError("empty inventory under isolated profile")
            return dict(
                scope=scope,
                serverInfo=a["serverInfo"],
                tools=tools,
                complete=True,
                method="isolated stdio, profile-specific",
            )
        finally:
            sel.close()
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                if p.poll() is None:
                    p.kill()
            p.wait()
            p.stdout.close()
            p.stdin.close()


def capture(scope, source=None, cmd=None, snapshot=None):
    from .core import manifest

    try:
        x = loads(Path(snapshot).read_bytes()) if snapshot else stdio(cmd, scope)
        manifest(x)
        if x["scope"] != scope:
            raise ValueError("scope mismatch")
        return x
    except Exception as e:
        partial = dict(
            scope=scope,
            status="INCOMPLETE",
            complete=False,
            tools=[],
            reason=type(e).__name__,
            static=[],
        )
        if source:
            try:
                partial["static"] = extract(source)
            except Exception:
                partial["reason"] += " + unsupported source"
        return partial
