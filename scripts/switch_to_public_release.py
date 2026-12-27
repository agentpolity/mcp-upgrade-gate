"""Switch the two quickstarts only after the reviewed release is on PyPI."""

import argparse
import hashlib
import io
import json
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "mcp-upgrade-gate"
VERSION = "0.1.0"
REPO = "https://github.com/agentpolity/mcp-upgrade-gate"
WHEEL = f"mcp_upgrade_gate-{VERSION}-py3-none-any.whl"
COMMAND = "uvx mcp-upgrade-gate demo"


def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()


def verify(root):
    # An unversioned uvx invocation must resolve to this reviewed release.
    metadata = json.loads(fetch(f"https://pypi.org/pypi/{PROJECT}/json"))
    info = metadata["info"]
    if (
        info["name"] != PROJECT
        or info["version"] != VERSION
        or info.get("yanked")
        or (info.get("project_urls") or {}).get("Repository") != REPO
    ):
        raise ValueError(
            "The current PyPI release does not match this project and version."
        )
    matches = [
        f for f in metadata["urls"] if f["filename"] == WHEEL and not f.get("yanked")
    ]
    if len(matches) != 1:
        raise ValueError("Expected one available release wheel.")
    asset = matches[0]
    url = urllib.parse.urlsplit(asset["url"])
    if (url.scheme, url.netloc) != ("https", "files.pythonhosted.org"):
        raise ValueError("Unexpected PyPI wheel host.")
    body = fetch(asset["url"])
    if hashlib.sha256(body).hexdigest() != asset["digests"]["sha256"]:
        raise ValueError("Downloaded bytes differ from the PyPI receipt.")
    # Build timestamps and dist-info may differ across builders.
    with (
        zipfile.ZipFile(root / "docs" / WHEEL) as local,
        zipfile.ZipFile(io.BytesIO(body)) as published,
    ):

        def payload(z):
            return {
                k: z.read(k)
                for k in z.namelist()
                if ".dist-info/" not in k or k.endswith("/entry_points.txt")
            }

        expected = payload(local)
        if "mcp_upgrade_gate/cli.py" not in expected or payload(published) != expected:
            raise ValueError(
                "PyPI package code, data or CLI entry points differ from the reviewed wheel."
            )


def replace_block(text, key, value, *, js=False):
    before, after = ("// ", "") if js else ("<!-- ", " -->")
    start = f"{before}gate:{key}{after}"
    end = f"{before}/gate:{key}{after}"
    if (
        text.count(start) != 1
        or text.count(end) != 1
        or text.index(end) <= text.index(start)
    ):
        raise ValueError(f"Missing or ambiguous {key} markers.")
    return text.split(start)[0] + start + "\n" + value + "\n" + end + text.split(end)[1]


def switch(root):
    verify(root)
    readme, page = root / "README.md", root / "docs/index.html"
    md, html = readme.read_text(), page.read_text()
    md = replace_block(
        md, "install", f"With Python 3.11+ and uv, run\n\n```sh\n{COMMAND}\n```"
    )
    md = replace_block(
        md,
        "action",
        "Use the official Action at the version below or a reviewed full commit.",
    )
    html = replace_block(
        html,
        "install",
        f"const quickStart=['{COMMAND}','PyPI · Demo exits 1 by design.'];\n"
        "const actionHelp='Use the official Action with a read-only checkout.';",
        js=True,
    )
    html = replace_block(
        html,
        "action",
        "<p>Use the official Action with a read-only checkout and no secrets. Pin a reviewed commit in production.</p>",
    )
    changes = {
        p: text for p, text in [(readme, md), (page, html)] if p.read_text() != text
    }
    for path, text in changes.items():
        path.write_text(text)
    print(f"Verified {PROJECT} {VERSION}. Updated {len(changes)} quickstart files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify-only", action="store_true", help="Check PyPI without editing files"
    )
    args = parser.parse_args()
    try:
        if args.verify_only:
            verify(ROOT)
            print("Verified the public PyPI release against the local wheel.")
        else:
            switch(ROOT)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(f"Release check or switch failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
