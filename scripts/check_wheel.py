"""Check source and notice consistency without importing the release wheel."""

import sys
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

root = Path(__file__).resolve().parents[1]
project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
version = project["version"]
wheel_name = f"mcp_upgrade_gate-{version}-py3-none-any.whl"
info = f"mcp_upgrade_gate-{version}.dist-info"
if not __debug__:
    raise RuntimeError("Run without -O")
path = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "docs" / wheel_name
assert path.name == wheel_name
with zipfile.ZipFile(path) as archive:
    assert archive.testzip() is None
    metadata = BytesParser().parsebytes(archive.read(f"{info}/METADATA"))
    for key, value in {
        "Name": project["name"],
        "Version": version,
        "License-Expression": project["license"],
        "Requires-Python": project["requires-python"],
    }.items():
        assert metadata[key] == value, key
    assert set(metadata.get_all("Project-URL") or []) == {
        f"{name}, {url}" for name, url in project["urls"].items()
    }, "Outdated project links in the wheel"
    assert b"mcp-upgrade-gate = mcp_upgrade_gate.cli:main" in archive.read(
        f"{info}/entry_points.txt"
    )
    for name in project["license-files"]:
        assert archive.read(f"{info}/licenses/{name}") == (root / name).read_bytes(), (
            name
        )
    src = root / "src"
    expected = {
        f.relative_to(src).as_posix()
        for f in (src / "mcp_upgrade_gate").rglob("*")
        if f.is_file() and "__pycache__" not in f.parts and not f.name.startswith(".")
    }
    assert {
        k for k in archive.namelist() if k.startswith("mcp_upgrade_gate/")
    } == expected
    for k in expected:
        assert archive.read(k) == (src / k).read_bytes(), k
print(
    f"{path.name} matches {len(expected)} source files, CLI entry point, metadata and legal notices."
)
