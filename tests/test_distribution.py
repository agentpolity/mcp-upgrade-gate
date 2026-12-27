import json
import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def config(path):
    # Preserve GitHub's "on" key rather than interpreting it as a YAML 1.1 boolean.
    return yaml.load((ROOT / path).read_text(), Loader=yaml.BaseLoader)


def test_pins_and_action_version():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["license"] == "Apache-2.0"
    assert project["requires-python"] == ">=3.11"
    action = config("action.yml")
    assert action["branding"] == {"icon": "shield", "color": "blue"}
    commands = [s for s in action["runs"]["steps"] if "run" in s]
    assert commands and all(s["shell"] == "bash" for s in commands)
    expected = f"{project['name']}=={project['version']}"
    assert f"--from '{expected}'" in commands[0]["run"]
    pattern = re.compile(r"^[\w.-]+/[\w.-]+@[0-9a-f]{40} +# v\d+\.\d+\.\d+$")
    for path in [ROOT / "action.yml", *(ROOT / ".github/workflows").glob("*.yml")]:
        for ref in re.findall(
            r"^\s*(?:- )?uses:\s*(.+)$", path.read_text(), re.MULTILINE
        ):
            assert ref == "./" or pattern.fullmatch(ref), (path, ref)


def test_release_boundary():
    release = config(".github/workflows/release.yml")
    assert release["on"] == {"push": {"tags": ["v[0-9]+.[0-9]+.[0-9]+"]}}
    assert release["permissions"] == {}
    assert set(release["jobs"]) == {"build", "publish-pypi"}
    build = release["jobs"]["build"]
    publish = release["jobs"]["publish-pypi"]
    assert build["permissions"] == {"contents": "read"}
    assert "environment" not in build
    assert publish["permissions"] == {"id-token": "write"}
    assert publish["needs"] == "build" and publish["environment"] == "pypi"
    assert [s["uses"].split("@")[0] for s in publish["steps"]] == [
        "actions/download-artifact",
        "pypa/gh-action-pypi-publish",
    ]
    assert publish["steps"][-1]["with"] == {"attestations": "true"}


def test_attribution_and_explorer_data():
    b = json.loads((ROOT / "docs/leaderboard.json").read_bytes())
    text = (ROOT / "docs/index.html").read_text()
    data = re.search(
        r'<script id="data" type="application/json">(.*?)</script>', text, re.DOTALL
    )
    assert json.loads(data[1]) == b
    notice = (ROOT / "NOTICE").read_text()
    attribution = b["attribution"]
    for field in ["title", "author", "changes", "license"]:
        assert attribution[field] in notice and attribution[field] in text
    for source in attribution["source"]:
        assert source in notice and source in text
    assert "template=data-correction.yml" in text
    assert (ROOT / ".github/ISSUE_TEMPLATE/data-correction.yml").is_file()
    assert not re.search(
        r'<(?:script|link|img) [^>]*(?:src|href)="https?://',
        text.replace(
            '<link rel="canonical" href="https://agentpolity.github.io/mcp-upgrade-gate/">',
            "",
        ),
    )
    pairs = [x for x in b["cases"] if not x["control"] and x["metrics"]]
    assert len(pairs) == 12
    assert len([p for p in pairs if p["tests"]]) == 3
    assert sum(len(p["tests"]) for p in pairs) == 7
    assert len({x["slug"] for x in b["cases"]}) == 18


def test_docs_and_action_pin_example():
    html = (ROOT / "docs/index.html").read_text()
    readme = (ROOT / "README.md").read_text()
    example = re.search(r'<pre id="ci">(.*?)</pre>', html, re.DOTALL)[1]
    assert example in readme and len(example.splitlines()) <= 10
    assert re.search(r"actions/checkout@[0-9a-f]{40}", example)
    assert "persist-credentials: false" in example
