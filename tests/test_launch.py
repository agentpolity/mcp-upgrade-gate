import hashlib
import importlib.util
import io
import json
import shutil
import tomllib
import urllib.error
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "gate_launch", ROOT / "scripts/switch_to_public_release.py"
)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


def test_official_identity():
    urls = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["urls"]
    repo = "https://github.com/agentpolity/mcp-upgrade-gate"
    assert urls == {
        "Homepage": repo,
        "Repository": repo,
        "Issues": repo + "/issues",
        "Changelog": repo + "/blob/main/CHANGELOG.md",
        "Leaderboard": "https://agentpolity.github.io/mcp-upgrade-gate/",
    }
    for path in [
        "README.md",
        "docs/index.html",
        "NOTICE",
        "RELEASING.md",
        "SECURITY.md",
        "SHOW_HN.md",
        "ORG_PROFILE_README.md",
    ]:
        assert repo in (ROOT / path).read_text()
    assert len((ROOT / "ORG_PROFILE_README.md").read_text().split()) <= 80
    for path in ["README.md", "docs/index.html"]:
        assert "agentpolity/mcp-upgrade-gate@v0.1.0" in (ROOT / path).read_text()
        assert (
            repo + "/issues/new?template=data-correction.yml"
            in (ROOT / path).read_text()
        )


@pytest.fixture
def staged(tmp_path):
    (tmp_path / "docs").mkdir()
    for f in ["README.md", "docs/index.html"]:
        shutil.copyfile(ROOT / f, tmp_path / f)
    with zipfile.ZipFile(tmp_path / "docs" / release.WHEEL, "w") as z:
        z.writestr("mcp_upgrade_gate/cli.py", "example")
    return tmp_path


def stub_pypi(root, monkeypatch, *, yanked=False, wrong=False):
    body = (root / "docs" / release.WHEEL).read_bytes()
    if wrong:
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            z.writestr("mcp_upgrade_gate/cli.py", "different")
        body = stream.getvalue()
    payload = {
        "info": {
            "name": release.PROJECT,
            "version": release.VERSION,
            "project_urls": {"Repository": release.REPO},
        },
        "urls": [
            {
                "filename": release.WHEEL,
                "url": "https://files.pythonhosted.org/" + release.WHEEL,
                "yanked": yanked,
                "digests": {"sha256": hashlib.sha256(body).hexdigest()},
            }
        ],
    }
    monkeypatch.setattr(
        release,
        "fetch",
        lambda url: json.dumps(payload).encode() if url.endswith("/json") else body,
    )


def quickstarts(root):
    return [(root / f).read_text() for f in ["README.md", "docs/index.html"]]


@pytest.mark.parametrize("reason", ["unpublished", "yanked", "changed"])
def test_switch_refuses_unverified_wheel(staged, monkeypatch, reason):
    before = quickstarts(staged)
    if reason == "unpublished":

        def missing(url):
            raise urllib.error.HTTPError(url, 404, "missing", {}, None)

        monkeypatch.setattr(release, "fetch", missing)
    else:
        stub_pypi(
            staged, monkeypatch, yanked=reason == "yanked", wrong=reason == "changed"
        )
    with pytest.raises((ValueError, urllib.error.HTTPError)):
        release.switch(staged)
    assert quickstarts(staged) == before


def test_switch_published_is_repeatable(staged, monkeypatch):
    stub_pypi(staged, monkeypatch)
    release.switch(staged)
    after = quickstarts(staged)
    for doc in after:
        assert release.COMMAND in doc and "Pre-release" not in doc
    release.switch(staged)
    assert quickstarts(staged) == after


def test_both_placements_checked_before_edit(staged, monkeypatch):
    stub_pypi(staged, monkeypatch)
    (staged / "docs/index.html").write_text("missing blocks")
    before = quickstarts(staged)
    with pytest.raises(ValueError):
        release.switch(staged)
    assert quickstarts(staged) == before
