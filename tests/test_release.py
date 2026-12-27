import json

from mcp_upgrade_gate.capture import capture
from mcp_upgrade_gate.cli import main
from mcp_upgrade_gate.core import DATA, loads
from mcp_upgrade_gate.engine import analyze
from mcp_upgrade_gate.repo import scan


def test_external_demo(capsys):
    assert main(["--json", "demo"]) == 1
    a = json.loads(capsys.readouterr().out)
    assert {
        "PERMISSION_BYPASS",
        "CONTEXT_BLOAT",
        "CACHE_BUST",
        "BREAKING_CONTRACT",
        "SILENT_DRIFT",
        "UNSUPPORTED",
    } <= {x["code"] for x in a["findings"]}


def test_no_renames_without_receipt():
    d = loads((DATA / "demo.json").read_bytes())
    d.pop(".mcp-upgrade-gate.yaml")
    f = analyze(scan(d.items()))["findings"]
    assert not any(x["code"] == "PERMISSION_BYPASS" for x in f)
    assert any(
        x.get("target") == "actions_run_trigger" and x["code"] == "UNSUPPORTED"
        for x in f
    )


def test_history_can_show_old_case_without_manifests():
    f = analyze(scan([("AGENTS.md", "Use nextjs_call")]))["findings"]
    assert next(x for x in f if x["code"] == "HISTORICAL_MATCH")["archived_checks"]


def test_uvx_and_jsonc():
    raw = """{"servers":{"test":{"command":"uvx","args":["mcp-server-for-oscal==0.12.0",],},},}"""
    assert not scan([(".vscode/mcp.json", raw)])["issues"]


def test_capture_prefers_file(tmp_path):
    pin = tmp_path / "p.json"
    pin.write_text(
        json.dumps(
            dict(
                tools=[dict(name="x", inputSchema={"type": "object"})],
                complete=True,
                scope="ui",
            )
        )
    )
    assert capture("ui", cmd=["/not/a/command"], snapshot=pin)["complete"]
    assert not capture("other", cmd=["/not/a/command"], snapshot=pin)["complete"]


def test_no_partial_deletions():
    d = loads((DATA / "demo.json").read_bytes())
    d[".mcp-upgrade/current/github.json"] = (
        '{"complete":true,"scope":"x","tools":[],"nextCursor":"n"}'
    )
    f = [x for x in analyze(scan(d.items()))["findings"] if x.get("server") == "github"]
    assert [x["code"] for x in f] == ["INCOMPLETE"]


def test_input_widening_does_not_block():
    d = loads((DATA / "demo.json").read_bytes())
    x, y = ".mcp-upgrade/baseline/mongodb.json", ".mcp-upgrade/current/mongodb.json"
    d[x], d[y] = d[y], d[x]
    assert not any(
        t["code"] == "BREAKING_CONTRACT" and t.get("server") == "mongodb"
        for t in analyze(scan(d.items()))["findings"]
    )


def test_source_export_without_git(tmp_path):
    from mcp_upgrade_gate.repo import files

    for name, body in loads((DATA / "demo.json").read_bytes()).items():
        p = tmp_path / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(body)
    assert len(analyze(scan(files(tmp_path)))["comparisons"]) == 3
