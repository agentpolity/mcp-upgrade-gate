"""Read only tracked consumer files. No commands from the scanned repository run."""

import os
import re
import subprocess
import tomllib
from pathlib import Path

import json5
import yaml

from .core import digest, loads

FLAGS = {"--exclude-tools": "exclude", "--tools": "tools", "--toolsets": "toolsets"}
JSONS = (
    ".mcp.json",
    ".cursor/mcp.json",
    ".vscode/mcp.json",
    "claude_desktop_config.json",
)
TREF = re.compile(r"(?<![\w-])mcp__([a-zA-Z0-9_.-]+?)__([a-zA-Z0-9_.-]+|\*)")


def flag(text, word):
    return next((j for j, x in enumerate(text.splitlines(), 1) if word in x), 1)


def kind(path):
    p = Path(path)
    if any(path == f or path.endswith("/" + f) for f in JSONS):
        return "client"
    if path.endswith(".claude/settings.json"):
        return "settings"
    if p.name in ("package.json", "pyproject.toml"):
        return "deps"
    if (
        re.search(
            r"(?:^|/)\.(?:claude|agents|cursor)/skills/[^/]+/SKILL\.md$|(?:^|/)\.github/agents/[^/]+\.md$",
            path,
        )
        or p.name in ("CLAUDE.md", "AGENTS.md")
        or path.endswith(".github/copilot-instructions.md")
    ):
        return "doc"
    if re.search(
        r"(?:^|/)(?:\.mcp-upgrade/.*|(?:mcp[-_.])?(?:calls|examples|history))\.jsonl$",
        path,
    ):
        return "example"
    if path == ".mcp-upgrade-gate.yaml":
        return "policy"
    if re.fullmatch(r"\.mcp-upgrade/(baseline|first|current)/[\w.-]+\.json", path):
        return "manifest"


def files(root, rev=None):
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(root), *args], stderr=subprocess.DEVNULL
        )

    if rev:
        if not re.fullmatch(r"[\w./-]+", rev) or rev.startswith("-"):
            raise ValueError("invalid ref")
        oid = git("rev-parse", "--verify", rev + "^{commit}").decode().strip()
        names = git("ls-tree", "--name-only", "-r", "-z", oid)
    else:
        try:
            names = git("ls-files", "-z")
        except (OSError, subprocess.CalledProcessError):
            names = b"\0".join(
                os.fsencode(str(p.relative_to(root)))
                for p in root.rglob("*")
                if kind(p.relative_to(root).as_posix())
                and not set(p.parts) & {".git", ".venv", "node_modules"}
            )
    for raw in names.split(b"\0"):
        if not raw:
            continue
        path = os.fsdecode(raw)
        if not kind(path):
            continue
        p = root / path
        if rev:
            buf = git("cat-file", "blob", oid + ":" + path)
        else:
            if not p.is_file() or p.resolve() != p.absolute():
                continue
            buf = p.read_bytes()
        yield path, buf.decode("utf-8-sig", errors="replace")


def yaml_map(text):
    class Safe(yaml.SafeLoader):
        pass

    def mapping(loader, node, deep=False):
        keys = [k.value for k, _ in node.value]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate keys")
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    Safe.construct_mapping = mapping
    obj = yaml.load(text, Loader=Safe) or {}
    if not isinstance(obj, dict):
        raise ValueError("expected mapping")
    digest(obj)
    return obj


def scan(entries):
    out = {
        "refs": [],
        "issues": [],
        "servers": {},
        "calls": [],
        "current": {},
        "baseline": {},
        "first": {},
        "policy": {},
        "files": [],
        "docs": [],
    }
    for path, text in entries:
        what = kind(path)
        if not what:
            continue
        out["files"].append(path)

        def issue(code, msg, line=1):
            out["issues"].append(dict(code=code, reason=msg, file=path, line=line))

        def ref(server, tool, k, line):
            if not server or not tool:
                return
            r = dict(server=server, tool=tool, kind=k, file=path, line=line)
            if r not in out["refs"]:
                out["refs"].append(r)

        def parse_name(raw, k, line):
            m = TREF.fullmatch(raw)
            if m:
                ref(m[1], m[2], k, line)
            elif "/" in raw and raw.count("/") == 1:
                ref(*raw.split("/"), k, line)
            elif raw.startswith("mcp__") and raw.count("__") == 1:
                ref(raw[5:], "*", k, line)
            elif raw.startswith("mcp__"):
                issue("UNSUPPORTED", "unrecognized MCP selector", line)

        def dep(name, ver, lineno):
            if not re.fullmatch(r"=?v?\d+\.\d+\.\d+(?:-[\w.-]+)?", str(ver)):
                issue(
                    "UNPINNED",
                    name + " has no exact version in this declaration",
                    lineno,
                )

        try:
            if what == "policy":
                out["policy"] = yaml_map(text)
            if what == "manifest":
                key = path.split("/")[1]
                out[key][Path(path).stem] = loads(text)
            if what == "client":
                data = json5.loads(text, allow_duplicate_keys=False)
                digest(data)
                table = data[
                    "servers" if path.endswith(".vscode/mcp.json") else "mcpServers"
                ]
                for server, cfg in table.items():
                    args = cfg.get("args", [])
                    cmd = Path(cfg.get("command", "")).name
                    line = flag(text, server)
                    if (
                        str(cfg.get("url", "")).rstrip("/")
                        == "https://mcp.linear.app/sse"
                    ):
                        issue(
                            "DEPRECATED_ENDPOINT",
                            "Linear documents migration to /mcp",
                            flag(text, "mcp.linear.app/sse"),
                        )
                    if not isinstance(args, list) or not all(
                        isinstance(a, str) for a in args
                    ):
                        raise ValueError("invalid args")
                    ident = next(
                        (
                            a
                            for a in args
                            if "mcp" in a.lower() and not a.startswith("-")
                        ),
                        cmd,
                    )
                    key = re.sub(r"(?<!^)(?:@|==)[^/]+$", "", ident)
                    out["servers"].setdefault(server, []).append(
                        {
                            "package": key
                            if re.fullmatch(r"[@\w./-]+", key)
                            else "configured",
                            "file": path,
                            "line": line,
                        }
                    )
                    if (
                        cmd in ("npx", "npx.cmd", "uvx", "bunx", "pnpx")
                        and ident == cmd
                    ):
                        issue(
                            "UNSUPPORTED",
                            server + " has a dynamic or unknown package declaration",
                            line,
                        )
                    elif (
                        cmd in ("npx", "npx.cmd", "uvx", "bunx", "pnpx")
                        and ident != cmd
                    ):
                        dep(
                            key if re.fullmatch(r"[@\w./-]+", key) else server,
                            ident[len(key) + 1 :],
                            flag(text, ident),
                        )
                    elif "@latest" in " ".join(args):
                        issue("UNPINNED", server + " uses @latest", line)
                    pos = text.find(server)
                    for i, a in enumerate(args):
                        hit = text.find('"' + a + '"', max(pos, 0))
                        if hit < 0:
                            hit = text.find(a, max(pos, 0))
                        if hit >= 0:
                            pos = hit + len(a) + 1
                        f, sep, val = a.partition("=")
                        if f not in FLAGS:
                            continue
                        if not sep:
                            val = args[i + 1] if i + 1 < len(args) else ""
                        if not val or val.startswith("-"):
                            issue(
                                "UNSUPPORTED", "missing " + f + " value", flag(text, a)
                            )
                            continue
                        for tool in val.split(","):
                            if re.fullmatch(r"[\w.*:-]+", tool.strip()):
                                ref(
                                    server,
                                    tool.strip(),
                                    FLAGS[f],
                                    text.count("\n", 0, text.find(val, hit)) + 1
                                    if hit >= 0 and text.find(val, hit) >= 0
                                    else flag(text, tool.strip()),
                                )
                            else:
                                issue("UNSUPPORTED", "dynamic " + f, flag(text, a))
                    for field, k in [
                        ("X-MCP-Tools", "tools"),
                        ("X-MCP-Exclude-Tools", "exclude"),
                    ]:
                        vals = cfg.get("headers", {}).get(field, [])
                        if isinstance(vals, str):
                            vals = vals.split(",")
                        for v in vals:
                            ref(server, v.strip(), k, flag(text, v))
            if what == "settings":
                data = loads(text)

                # Use YAML's JSON-compatible node marks, so the same name in allow and deny keeps both lines.
                def pairs(node):
                    return {k.value: v for k, v in node.value}

                if "permissions" in data:
                    perms = pairs(
                        pairs(yaml.compose(text, Loader=yaml.SafeLoader))["permissions"]
                    )
                    for k in ["allow", "deny"]:
                        if k in perms:
                            if not isinstance(perms[k], yaml.SequenceNode):
                                raise ValueError("permissions list")
                            for n in perms[k].value:
                                parse_name(n.value, k, n.start_mark.line + 1)
            if what == "doc":
                offset = 0
                text = text.replace("\r\n", "\n")
                if text.startswith("---\n"):
                    match = re.search(r"^---[ \t]*$", text[4:], re.M)
                    if not match:
                        raise ValueError("frontmatter")
                    front = text[4 : 4 + match.start()]
                    yaml_map(front)
                    offset = front.count("\n") + 2
                    for key, node in (
                        yaml.compose(front, Loader=yaml.SafeLoader)
                        or yaml.MappingNode("", [])
                    ).value:
                        if key.value not in (
                            "allowed-tools",
                            "disallowed-tools",
                            "tools",
                        ):
                            continue
                        for v in (
                            node.value
                            if isinstance(node, yaml.SequenceNode)
                            else [node]
                        ):
                            for raw in re.split(r"[,\s]+", v.value):
                                parse_name(raw, key.value, v.start_mark.line + 2)
                for n, line in enumerate(text.splitlines()[offset:], offset + 1):
                    for m in TREF.finditer(line):
                        ref(m[1], m[2].rstrip("."), "prompt", n)
                    out["docs"].append((path, n, line))
            if what == "deps":
                if path.endswith(".json"):
                    data = loads(text)
                    for key in [
                        "dependencies",
                        "devDependencies",
                        "optionalDependencies",
                        "peerDependencies",
                    ]:
                        for name, v in data.get(key, {}).items():
                            if "mcp" in name.lower():
                                dep(name, v, flag(text, name))
                else:
                    data = tomllib.loads(text)
                    pr = data.get("project", {})
                    for group in (
                        [pr.get("dependencies", [])]
                        + list(pr.get("optional-dependencies", {}).values())
                        + list(data.get("dependency-groups", {}).values())
                    ):
                        for v in group:
                            if isinstance(v, str) and "mcp" in v.lower():
                                dep(
                                    re.split(r"[ ~<>=!;]", v)[0],
                                    v.partition("==")[2].split(";")[0].strip(),
                                    flag(text, v),
                                )
                    for name, v in (
                        data.get("tool", {})
                        .get("poetry", {})
                        .get("dependencies", {})
                        .items()
                    ):
                        if "mcp" in name.lower():
                            dep(name, v, flag(text, name))
            if what == "example":
                for n, row in enumerate(text.splitlines(), 1):
                    if not row.strip():
                        continue
                    try:
                        x = loads(row)
                        p = x.get("params", x)
                        server = x["server"]
                        tool = p.get("tool", p.get("name"))
                        args = p["arguments"]
                        if not isinstance(args, dict) or not all(
                            isinstance(a, str) and a for a in (server, tool)
                        ):
                            raise ValueError()
                        ref(server, tool, "example", n)
                        out["calls"].append(
                            (server, tool, args, dict(file=path, line=n))
                        )
                    except Exception:
                        issue("UNSUPPORTED", "unreadable saved call", n)
        except Exception as exc:
            issue(
                "INCOMPLETE" if what == "manifest" else "UNSUPPORTED",
                "cannot parse " + what + " (" + type(exc).__name__ + ")",
            )
    return out
