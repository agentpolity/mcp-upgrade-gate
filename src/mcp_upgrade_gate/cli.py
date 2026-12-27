import argparse
import html
import json
import re
import sys
from pathlib import Path

from .capture import capture
from .core import digest, manifest
from .engine import BLOCK, analyze, incremental
from .repo import files, scan


def save(p, x):
    p = Path(p)
    if p.is_symlink():
        raise ValueError("symlink output")
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n")


def text(r):
    f = r["findings"]
    lines = [
        "MCP Upgrade Gate  /  offline  /  no telemetry",
        f"{len(r['files'])} files · {len(r['references'])} references · {len(r['comparisons'])} compared pairs",
    ]
    if not r["comparisons"] and not r["references"] and not f:
        lines.append("No supported MCP references found. Try mcp-upgrade-gate demo.")
    for s in r["comparisons"]:
        lines.append(
            f"{s['server']}  {s['old_count']} → {s['new_count']} tools   {s['old_tokens']} → {s['new_tokens']} tokens   {s['old'][:10]} → {s['new'][:10]}"
        )
    for i in f:
        tag = "BLOCK" if i["code"] in BLOCK else "WARN"
        lines.append(
            f"{tag} {i['code']}  {i['file']}:{i['line']}  {i.get('server', '')}/{i.get('tool', '')}  {i['reason']}  [{i['id']}]"
        )
        if i.get("target"):
            lines.append("  successor: " + i["target"])
        if "example" in i:
            lines.append(
                "  "
                + i["path"]
                + "  old ✓  new ✗  "
                + json.dumps(i["example"], ensure_ascii=True, sort_keys=True)
            )
        if "rule" in i:
            lines.append("  rule " + i["rule"])
        if i.get("comparison"):
            lines.append("  " + i["comparison"])
        if i.get("saved"):
            lines.extend(
                "  saved call " + x["file"] + ":" + str(x["line"]) for x in i["saved"]
            )
        for check in i.get("archived_checks", []):
            lines.append(
                "  historical only · "
                + check["path"]
                + " · "
                + json.dumps(check["example"], ensure_ascii=True, sort_keys=True)
            )
        if i.get("source"):
            lines.append("  " + i["source"])
        shown = {(i["file"], i["line"])}
        for q in i.get("locations", [])[1:]:
            if q.get("kind") != "example" and (q["file"], q["line"]) not in shown:
                shown.add((q["file"], q["line"]))
                lines.append(f"  also {q['file']}:{q['line']}")
    lines.append(
        f"{sum(i['code'] in BLOCK for i in f)} blocking · {sum(i['code'] not in BLOCK for i in f)} warnings. Not a security guarantee."
    )
    return re.sub(
        r"[\x00-\x09\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]",
        lambda m: ascii(m[0])[1:-1],
        "\n".join(lines),
    ).replace("CAN’T TELL", "CAN'T TELL")


def sarif(r):
    results = []
    for i in r["findings"]:
        results.append(
            {
                "ruleId": i["code"],
                "level": "error" if i["code"] in BLOCK else "warning",
                "message": {"text": i["reason"] + " " + i.get("tool", "")},
                "partialFingerprints": {"mcpUpgradeGate/v1": i["id"]},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": i["file"]},
                            "region": {"startLine": i["line"]},
                        }
                    }
                ],
            }
        )
    return {
        "version": "2.1.0",
        "runs": [
            {"tool": {"driver": {"name": "MCP Upgrade Gate"}}, "results": results}
        ],
    }


def execute(argv):
    p = argparse.ArgumentParser(prog="mcp-upgrade-gate")
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--base", help="git revision for incremental CI")
    p.add_argument("--json", action="store_true")
    p.add_argument("--calls", type=Path, help="explicit local JSONL call file")
    p.add_argument("--sarif")
    p.add_argument("--summary")
    sub = p.add_subparsers(dest="action")
    sub.add_parser("demo")
    a = sub.add_parser("approve")
    a.add_argument("name", nargs="?")
    c = sub.add_parser("capture")
    c.add_argument("name")
    c.add_argument("--source")
    c.add_argument("--scope", required=True)
    c.add_argument("--snapshot")
    c.add_argument("--stdio", nargs=argparse.REMAINDER)
    args = p.parse_args(argv)
    root = args.root.resolve()
    store = root / ".mcp-upgrade"
    if args.action == "demo":
        from .core import DATA, loads

        now = scan(loads((DATA / "demo.json").read_bytes()).items())
    elif args.action:
        if getattr(args, "name", None) and not re.fullmatch(r"[\w.-]+", args.name):
            raise ValueError("unsafe server id")
        if any(
            x.is_symlink()
            for x in (store, store / "first", store / "current", store / "baseline")
        ):
            raise ValueError("symlink pin directory")
        if args.action == "capture":
            x = capture(args.scope, args.source, args.stdio, args.snapshot)
            save(store / "current" / (args.name + ".json"), x)
            print(
                x.get("status", "ok"),
                args.name,
                "declared",
                len(x["tools"]),
                "static names",
                len(x.get("static", [])),
            )
            return 0
        paths = (
            [store / "current" / (args.name + ".json")]
            if args.name
            else sorted((store / "current").glob("*.json"))
        )
        if not paths:
            raise ValueError("no candidates")
        from .core import loads

        for path in paths:
            if path.is_symlink():
                raise ValueError("refuse symlink")
            record = loads(path.read_bytes())
            manifest(record)
            if not record["tools"]:
                raise ValueError("empty inventory")
            pin = store / "first" / path.name
            if not pin.exists():
                previous = store / "baseline" / path.name
                if previous.is_symlink():
                    raise ValueError("symlink baseline")
                first = loads(previous.read_bytes()) if previous.exists() else record
                manifest(first)
                save(pin, first)
            save(store / "baseline" / path.name, record)
            print("Approved", path.stem, digest(record)[:16])
        return 0
    else:
        entries = list(files(root))
        if args.calls:
            if args.base:
                raise ValueError("explicit local calls cannot be used in Git base mode")
            entries.append((".mcp-upgrade/imported.jsonl", args.calls.read_text()))
        now = scan(entries)
    if args.base:
        prev = scan(files(root, args.base))
        # PRs cannot silently rewrite policy, first pin or the comparison baseline.
        for k in ["policy", "first", "baseline"]:
            now[k] = prev[k]
        r = incremental(analyze(now), analyze(prev))
    else:
        r = analyze(now)
    if args.sarif:
        save(args.sarif, sarif(r))
    report = text(r)
    if args.summary:
        Path(args.summary).write_text(
            "### MCP Upgrade Gate\n\n<pre>" + html.escape(report) + "</pre>\n"
        )
    print(json.dumps(r, ensure_ascii=True, indent=2) if args.json else report)
    return int(any(i["code"] in BLOCK for i in r["findings"]))


def main(argv=None):
    try:
        return execute(argv)
    except Exception as e:
        print(
            "CAN'T TELL / INCOMPLETE: "
            + type(e).__name__
            + " while reading inputs or Git base",
            file=sys.stderr,
        )
        return 2
