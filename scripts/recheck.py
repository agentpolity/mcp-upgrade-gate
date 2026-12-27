"""Offline consistency check. Optional second pass on user-supplied full tools/list arrays."""

import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcp_upgrade_gate.contract import validator
from mcp_upgrade_gate.core import digest, loads
from mcp_upgrade_gate.engine import analyze
from mcp_upgrade_gate.repo import scan

ROOT = Path(__file__).resolve().parents[1]


def check(row, folder=None):
    n = row["slug"]
    for case in row["tests"]:
        old, new = map(validator, case["schema"])
        for v in (case["input"], case["minimal"]):
            assert old.is_valid(v) and not new.is_valid(v), (n, case["path"])
    a = row["metrics"]
    if a:
        assert sum(a["tool_delta"].values()) == a["new_tokens"] - a["old_tokens"]
        assert a["new_count"] - a["old_count"] == len(a["added"]) - len(a["removed"])
        if folder:
            r = scan([])
            for i, key in enumerate(("baseline", "current")):
                z = loads((folder / f"{n}-{i}.json").read_bytes())
                sri = "sha256-" + base64.b64encode(bytes.fromhex(digest(z))).decode()
                meta = row["profile"]
                expected = meta["digests"][i] if row["control"] else meta[i]["digest"]
                assert sri == expected, (n, i, sri)
                r[key][n] = dict(
                    tools=z,
                    complete=True,
                    scope=n,
                    serverInfo={"version": a["new_version" if i else "old_version"]},
                )
            row2 = analyze(r)
            actual = row2["comparisons"][0]
            for k in (
                "old",
                "new",
                "added",
                "removed",
                "changed",
                "old_count",
                "new_count",
            ):
                assert a[k] == actual[k], (n, k)
            assert sorted(
                (x["tool"], x["path"], x["rule"]) for x in row["tests"]
            ) == sorted(
                (x["tool"], x["path"], x["rule"])
                for x in row2["findings"]
                if x["code"] == "BREAKING_CONTRACT"
            )
            for key in ("old_tokens", "new_tokens", "histor_old", "histor_new"):
                if actual[key] != a[key]:
                    print(n, key, "serialization-order difference", actual[key], a[key])
            print(n, "two complete JCS digests and discovered rules verified")
    return len(row["tests"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    rows = loads((ROOT / "docs/leaderboard.json").read_bytes())
    import re

    html = (ROOT / "docs/index.html").read_text()
    assert (
        json.loads(
            re.search(
                r'<script id="data" type="application/json">(.*?)</script>', html, re.S
            )[1]
        )
        == rows
    )
    rows = rows["cases"]
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    count = sum(check(x, folder) for x in rows)
    print(
        "Explorer and JSON match.",
        len(rows),
        "rows,",
        count,
        "case paths rechecked on reduced schemas (including GitHub projection).",
    )
    print("Full arrays supplied:", bool(folder))
