import json
import socket
import subprocess

import pytest

from mcp_upgrade_gate.capture import capture, extract, pages
from mcp_upgrade_gate.cli import main
from mcp_upgrade_gate.contract import delta, validator
from mcp_upgrade_gate.core import digest, inspect_text, loads, stamp, tokens
from mcp_upgrade_gate.engine import analyze
from mcp_upgrade_gate.repo import scan


def mk(name="review", desc="Look up", s=None, **extra):
    return dict(
        name=name, description=desc, inputSchema=s or {"type": "object"}, **extra
    )


def pair(ts, **kwargs):
    return {
        "scope": "local-read",
        "serverInfo": {"version": "1"},
        "complete": True,
        "tools": ts,
        **kwargs,
    }


def inputs():
    return {
        ".mcp.json": {
            "mcpServers": {
                "github": {
                    "command": "npx",
                    "args": [
                        "-y",
                        "@github/mcp@latest",
                        "--exclude-tools",
                        "run_workflow",
                        "--tools=run_workflow",
                        "--toolsets",
                        "actions",
                    ],
                }
            }
        },
        ".vscode/mcp.json": {
            "servers": {"linear": {"url": "https://mcp.linear.app/sse"}}
        },
        ".cursor/mcp.json": {
            "mcpServers": {
                "chrome": {"command": "npx", "args": ["chrome-devtools-mcp@1.16.0"]}
            }
        },
        "claude_desktop_config.json": {
            "mcpServers": {"github": {"command": "example"}}
        },
        ".claude/settings.json": {
            "permissions": {
                "allow": ["mcp__github__*"],
                "deny": ["mcp__github__run_workflow"],
            }
        },
        "package.json": {
            "dependencies": {"@playwright/mcp": "^0.0.88", "@stripe/mcp": "0.3.4"}
        },
        "pyproject.toml": '[project]\ndependencies=["mcp>=1.2","mcp-server-for-oscal==0.12.0"]',
        ".github/agents/reviewer.md": "---\ntools: [github/run_workflow]\n---\n",
        "AGENTS.md": "Run run_workflow after review.",
        "CLAUDE.md": "Use mcp__github__run_workflow",
        ".github/copilot-instructions.md": "Call github/run_workflow",
        **{
            "."
            + d
            + "/skills/check/SKILL.md": "---\nallowed-tools: mcp__github__run_workflow\ndisallowed-tools:\n  - mcp__github__run_workflow\n---\nCall run_workflow."
            for d in ["agents", "cursor", "claude"]
        },
        ".mcp-upgrade/baseline/github.json": pair([mk("run_workflow")]),
        ".mcp-upgrade/current/github.json": pair([mk("actions_run_trigger")]),
        ".mcp-upgrade-gate.yaml": "policy_semantics:\n  github:\n    deny: literal\n    exclude: literal\n    disallowed-tools: literal\n",
    }


def encode(d):
    return [
        (k, v if isinstance(v, str) else json.dumps(v, indent=2)) for k, v in d.items()
    ]


def go(d):
    return analyze(scan(encode(d)))


def tagged(out, c):
    return [v for v in out["findings"] if v["code"] == c]


def single(a, b):
    return go(
        {".mcp-upgrade/baseline/demo.json": a, ".mcp-upgrade/current/demo.json": b}
    )


def test_repository():
    x = go(inputs())
    assert len(tagged(x, "UNPINNED")) == 3
    assert tagged(x, "DEPRECATED_ENDPOINT")
    assert {r["kind"] for r in x["references"]} >= {
        "exclude",
        "tools",
        "toolsets",
        "allow",
        "deny",
        "allowed-tools",
        "disallowed-tools",
        "prompt",
    }
    gaps = tagged(x, "PERMISSION_BYPASS")
    assert len(gaps) == 5
    assert any(v["file"] == ".claude/settings.json" and v["line"] == 7 for v in gaps)
    assert (
        len([v for v in gaps if v["line"] == 4 and v["file"].endswith("SKILL.md")]) == 3
    )
    assert tagged(x, "PERMISSION_EXPANSION")
    assert "AGENTS.md" in {v["file"] for v in x["references"]}


def test_no_callfile_required():
    a = inputs()
    for k in list(a):
        if k.startswith(".mcp-upgrade/"):
            a.pop(k)
    x = go(a)
    assert tagged(x, "REVIEW_ALIAS") and not tagged(x, "PERMISSION_BYPASS")


def test_alias_aware():
    d = inputs()
    d[".mcp-upgrade-gate.yaml"] = d[".mcp-upgrade-gate.yaml"].replace(
        "literal", "alias-aware"
    )
    assert not tagged(go(d), "PERMISSION_BYPASS")


def test_wildcard_denied():
    d = inputs()
    d[".claude/settings.json"]["permissions"]["deny"].append("mcp__github__*")
    assert not any(
        q["file"] == ".claude/settings.json" for q in tagged(go(d), "PERMISSION_BYPASS")
    )


def test_split():
    d = inputs()
    d[".mcp-upgrade-gate.yaml"] += "renames:\n  github:\n    run_workflow: [a,b]\n"
    d[".mcp-upgrade/current/github.json"] = pair([mk("a"), mk("b")])
    assert {x["target"] for x in tagged(go(d), "PERMISSION_BYPASS")} == {"a", "b"}


@pytest.mark.parametrize(
    "kw",
    [
        {"complete": False},
        {"scope": "other"},
        {"nextCursor": "more"},
        {"status": "exited"},
    ],
)
def test_partial(kw):
    x = single(pair([mk()]), pair([mk("new")], **kw))
    assert tagged(x, "INCOMPLETE") and not tagged(x, "BREAKING_CONTRACT")


def test_empty():
    assert tagged(single(pair([mk()]), pair([])), "INCOMPLETE")


def test_drift():
    first = pair([mk(desc="a")])
    a = pair([mk(desc="b")])
    b = pair([mk(desc="c")])
    x = go(
        {
            ".mcp-upgrade/first/s.json": first,
            ".mcp-upgrade/baseline/s.json": a,
            ".mcp-upgrade/current/s.json": b,
        }
    )
    assert len(tagged(x, "SILENT_DRIFT")) == 2


def test_tokenizer(monkeypatch):
    monkeypatch.setattr(socket, "socket", lambda *a: pytest.fail("network"))
    a = mk(desc="Measured 2026-08-10")
    b = mk(desc="Measured 2026-08-11")
    assert tokens(a) > 0 and stamp(a, b)
    assert tagged(single(pair([a]), pair([b])), "CACHE_BUST")
    assert tagged(single(pair([a]), pair([mk(desc=" alpha" * 800)])), "CONTEXT_BLOAT")
    assert not stamp(a, mk(desc="Edited 2026-08-11"))


def test_heuristics():
    a = mk(
        desc="delete \u200b\u202e<IMPORTANT>" + " " * 50,
        annotations={"readOnlyHint": True},
    )
    assert len(inspect_text(a)) == 5


def test_jcs():
    assert digest({"x": -0.0, "v": 1e-6}) == digest({"v": 0.000001, "x": 0})
    with pytest.raises(ValueError):
        loads('{"x":1,"x":2}')
    with pytest.raises(ValueError):
        loads('{"x":9223372036854775807}')
    a = mk()
    b = dict(reversed(list(a.items())))
    assert not single(pair([a]), pair([b]))["findings"]


@pytest.mark.parametrize(
    "lhs,rhs,kw",
    [
        ({"type": "string", "enum": ["a", "b"]}, {"enum": ["a"]}, "enum"),
        ({"type": ["integer", "string"]}, {"type": "string"}, "type"),
        ({"type": "number"}, {"type": "integer"}, "type"),
        ({"type": "array"}, {"type": "array", "minItems": 1}, "minItems"),
        ({"type": "object"}, {"type": "object", "required": ["q"]}, "required"),
        ({"type": "integer"}, {"type": "integer", "minimum": 3}, "minimum"),
    ],
)
def test_direction(lhs, rhs, kw):
    a, b = ({"type": "object", "properties": {"p": s}} for s in [lhs, rhs])
    hits = delta(a, b)[0]
    assert any(t["keyword"] == kw for t in hits)
    for t in hits:
        assert validator(a).is_valid(t["example"]) and not validator(b).is_valid(
            t["example"]
        )


def test_saved_value_kept_private():
    s = {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}}
    d = {
        ".mcp-upgrade/baseline/s.json": pair([mk(s=s)]),
        ".mcp-upgrade/current/s.json": pair([mk(s={**s, "required": ["id", "name"]})]),
        "calls.jsonl": '{"server":"s","tool":"review","arguments":{"id":"SECRET-SAMPLE"}}',
    }
    x = go(d)
    assert tagged(x, "BREAKING_CONTRACT")[0]["saved"][0]["line"] == 1
    assert "SECRET-SAMPLE" not in json.dumps(x)


def test_refusal():
    x = single(
        pair([mk()]),
        pair(
            [
                mk(
                    s={
                        "type": "object",
                        "properties": {"z": {"$ref": "https://example.invalid"}},
                    }
                )
            ]
        ),
    )
    assert tagged(x, "UNSUPPORTED") and not tagged(x, "BREAKING_CONTRACT")


def test_pages():
    def rpc(_, p):
        return (
            {"tools": [mk("a")], "nextCursor": "n"} if not p else {"tools": [mk("b")]}
        )

    assert len(pages(rpc)) == 2
    with pytest.raises(ValueError):
        pages(lambda *_: rpc("", {}))


def test_ast(tmp_path):
    ts = tmp_path / "i.ts"
    ts.write_text(
        'server.tool("a", {});\nserver.registerTool("b", {});\nserver.tool(x,{})'
    )
    assert [x["name"] for x in extract(ts)] == ["a", "b"]
    py = tmp_path / "i.py"
    py.write_text(
        '@mcp.tool()\ndef alpha():pass\n@mcp.tool(name="z")\ndef beta():pass\n'
    )
    x = capture("s", py, ["/nonexistent-unlaunchable"])
    assert not x["complete"] and [t["name"] for t in x["static"]] == ["alpha", "z"]


def git(root, *args):
    subprocess.run(
        ["git", "-C", str(root), *args], check=True, stdout=subprocess.DEVNULL
    )


def setup(root, d):
    for path, b in encode(d):
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(b)


def test_ci_and_approval(tmp_path):
    setup(tmp_path, inputs())
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(
        tmp_path,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-qm",
        "fixture",
    )
    args = ["--root", str(tmp_path)]
    assert main(args) == 1 and main(args + ["--base", "HEAD"]) == 0
    (tmp_path / "AGENTS.md").write_text("Different tool")
    setup(tmp_path, {".mcp-upgrade/current/github.json": pair([mk("new")])})
    assert main(args + ["--base", "HEAD", "--sarif", str(tmp_path / "out.sarif")]) == 1
    assert main(args + ["approve"]) == 0
    old = (tmp_path / ".mcp-upgrade/first/github.json").read_bytes()
    setup(tmp_path, {".mcp-upgrade/current/github.json": pair([mk("next")])})
    assert (
        main(args + ["approve"]) == 0
        and old == (tmp_path / ".mcp-upgrade/first/github.json").read_bytes()
    )


def test_policy_ignore():
    d = inputs()
    key = tagged(go(d), "PERMISSION_BYPASS")[0]["id"]
    d[".mcp-upgrade-gate.yaml"] += f'ignore: ["{key}"]\n'
    assert key not in [x["id"] for x in go(d)["findings"]]
