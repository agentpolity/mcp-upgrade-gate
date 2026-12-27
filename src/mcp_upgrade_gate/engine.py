import re

from .contract import delta
from .core import DATA, canonical, digest, inspect_text, loads, manifest, stamp, tokens

BLOCK = {"BREAKING_CONTRACT", "PERMISSION_BYPASS"}
DENY = {"deny", "exclude", "disallowed-tools"}
GITHUB = "https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go"


def builtins(s):
    if s not in ("github", "github-mcp-server"):
        return {}
    return {k: [v] for k, v in loads((DATA / "aliases.json").read_bytes()).items()}


def analyze(r, policy=None):
    cfg = policy if policy is not None else r["policy"]
    issues = []
    stats = []
    refs = list(r["refs"])
    ignored = cfg.get("ignore", [])

    def emit(code, reason, **details):
        item = dict(code=code, reason=reason, **details)
        # Fingerprints intentionally survive pure line shifts.
        stable = {
            k: v
            for k, v in item.items()
            if k
            not in ("line", "saved", "locations", "example", "old_valid", "new_valid")
        }
        if item.get("saved"):
            stable["savedFiles"] = sorted({x["file"] for x in item["saved"]})
        stable["refFiles"] = sorted(
            {(p["file"], p.get("kind", "")) for p in item.get("locations", [])}
        )
        item["id"] = digest(stable)[:20]
        if item["id"] not in ignored:
            issues.append(item)

    for x in r["issues"]:
        emit(**x)
    catalog = loads((DATA / "history.json").read_bytes())
    names = (
        set(r["current"])
        | set(r["baseline"])
        | set(r["servers"])
        | {x["server"] for x in refs}
    )
    # Inverted index avoids scanning every document once per archived tool.
    words = {}
    for file, n, line in r["docs"]:
        for w in set(re.findall(r"[\w-]+", line)):
            words.setdefault(w, []).append((file, n))
    if words.keys() & builtins("github").keys():
        names.add("github")
    for card in catalog:
        if words.keys() & set(card["risks"]) and not any(
            z["package"] == card["package"]
            for vals in r["servers"].values()
            for z in vals
        ):
            names.add(card["slug"])
    for server in sorted(names):
        cur = r["current"].get(server)
        base = r["baseline"].get(server)
        src = ".mcp-upgrade/current/" + server + ".json"

        def report(code, msg, tool="", loc=None, **kw):
            loc = (
                loc
                if loc is not None
                else [q for q in refs if q["server"] == server and q["tool"] == tool]
            )
            emit(
                code,
                msg,
                server=server,
                tool=tool,
                file=loc[0]["file"] if loc else src,
                line=loc[0]["line"] if loc else 1,
                locations=loc,
                **kw,
            )

        ren = {**builtins(server), **cfg.get("renames", {}).get(server, {})}
        sr = [q for q in refs if q["server"] == server]
        if not cur or not base:

            def mentions(tool):
                for file, n in words.get(tool, ()):
                    q = dict(server=server, tool=tool, file=file, line=n, kind="prompt")
                    if q not in refs:
                        refs.append(q)
                        sr.append(q)

            for tool in ren:
                mentions(tool)
            packages = {z["package"] for z in r["servers"].get(server, [])}
            for card in catalog:
                if card["package"] not in packages and card["slug"] != server:
                    continue
                for tool in card["names"]:
                    mentions(tool)
                    loc = [q for q in sr if q["tool"] == tool]
                    if loc and tool in card["risks"]:
                        report(
                            "HISTORICAL_MATCH",
                            card["pair"]
                            + " · check archived change. Installed version unknown",
                            tool,
                            loc,
                            source=card["url"],
                            archived_checks=card.get("checks", {}).get(tool, []),
                        )

            loc = sr or r["servers"].get(server, [])
            report(
                "INCOMPLETE",
                "CAN'T TELL: missing complete baseline or candidate",
                loc=loc,
            )
            for q in sr:
                if q["tool"] in ren:
                    report(
                        "REVIEW_ALIAS",
                        "historical mapping only, verify policy semantics",
                        q["tool"],
                        [q],
                        targets=ren[q["tool"]],
                        source=GITHUB if q["tool"] in builtins(server) else "local",
                    )
            for p in r["servers"].get(server, []):
                if p["package"] == "@stripe/mcp":
                    for q in sr:
                        if q["kind"] == "tools":
                            report(
                                "REVIEW_FLAG",
                                "@stripe/mcp 0.3.4 warns that --tools was removed. Verify the installed version.",
                                q["tool"],
                                [q],
                            )
            continue
        try:
            old, new = manifest(base), manifest(cur)
            if base["scope"] != cur["scope"]:
                raise ValueError("scope mismatch")
        except Exception:
            report(
                "INCOMPLETE",
                "CAN'T TELL: partial, invalid or differently scoped manifest",
            )
            continue
        all_names = old.keys() | new.keys()
        for file, n, line in r["docs"]:
            for m in re.finditer(r"(?<![\w.-])(?:([\w.-]+)/)?([\w.-]+)", line):
                prefix, name = m.groups()
                name = name.rstrip(".")
                if name not in all_names:
                    continue
                if prefix and prefix != server:
                    continue
                if (
                    not prefix
                    and sum(
                        any(
                            z.get("name") == name
                            for z in x.get("tools", [])
                            if isinstance(z, dict)
                        )
                        for x in r["baseline"].values()
                        if isinstance(x, dict)
                    )
                    > 1
                ):
                    emit("UNSUPPORTED", "ambiguous bare tool name", file=file, line=n)
                    continue
                ref = dict(server=server, tool=name, file=file, line=n, kind="prompt")
                if ref not in refs:
                    refs.append(ref)
                    sr.append(ref)

        def metrics(d, h=False):
            return {k: tokens(v, h) for k, v in d.items()}

        ot, nt = metrics(old), metrics(new)

        def summed(d):
            return sum(d.values())

        changes = sorted(
            k for k in old.keys() & new.keys() if digest(old[k]) != digest(new[k])
        )
        added = sorted(new.keys() - old.keys())
        removed = sorted(old.keys() - new.keys())

        def v(x):
            return x.get("serverInfo", {}).get("version")

        start = r["first"].get(server, base)
        try:
            if start["scope"] != cur["scope"]:
                raise ValueError()
            initial = canonical(start)
        except Exception:
            report("INCOMPLETE", "CAN'T TELL: first pin does not match scope")
            initial = None
        stat = dict(
            server=server,
            old=canonical(base),
            new=canonical(cur),
            initial=initial,
            old_version=v(base),
            new_version=v(cur),
            added=added,
            removed=removed,
            changed=changes,
            old_tokens=summed(ot),
            new_tokens=summed(nt),
            histor_old=summed(metrics(old, True)),
            histor_new=summed(metrics(new, True)),
            old_count=len(old),
            new_count=len(new),
            tool_delta={
                k: nt.get(k, 0) - ot.get(k, 0)
                for k in sorted(new.keys() | old.keys())
                if nt.get(k) != ot.get(k)
            },
        )
        stats.append(stat)
        if initial and initial != stat["new"] and initial != stat["old"]:
            report(
                "SILENT_DRIFT",
                "differs from first pin",
                initial=initial,
                current=stat["new"],
            )
        if v(base) and v(base) == v(cur) and stat["old"] != stat["new"]:
            report(
                "SILENT_DRIFT",
                "same serverInfo.version, different tool definitions",
                version=v(cur),
                changed=changes,
                old=stat["old"],
                new=stat["new"],
            )
        if stat["new"] != stat["old"] and (
            len(added) >= cfg.get("added_tools", 5)
            or summed(nt) - summed(ot) >= cfg.get("list_tokens", 500)
        ):
            report(
                "CONTEXT_BLOAT",
                "tool list grew",
                added=len(added),
                delta=summed(nt) - summed(ot),
            )
        for key in sorted(new):
            if key in changes and nt[key] - ot.get(key, 0) >= cfg.get(
                "tool_tokens", 128
            ):
                report(
                    "CONTEXT_BLOAT",
                    "single definition grew",
                    key,
                    delta=nt[key] - ot.get(key, 0),
                )
            for f in inspect_text(new[key]):
                report("SILENT_DRIFT", "heuristic only: " + f, key)
            if key not in changes:
                continue
            a, b = old[key], new[key]
            if stamp(a, b):
                report(
                    "CACHE_BUST", "date-only change, possible cache invalidation", key
                )
            for field in ("annotations", "description", "outputSchema"):
                if digest(a.get(field)) != digest(b.get(field)):
                    report(
                        "DEFINITION_CHANGED",
                        field + " changed",
                        key,
                        field=field,
                        before=digest(a.get(field)),
                        after=digest(b.get(field)),
                    )
            if digest(a["inputSchema"]) == digest(b["inputSchema"]):
                continue
            try:
                witnesses, bad, num = delta(
                    a["inputSchema"],
                    b["inputSchema"],
                    [
                        (x, loc)
                        for s, t, x, loc in r["calls"]
                        if s == server and t == key
                    ],
                )
            except Exception as exc:
                report(
                    "UNSUPPORTED",
                    "CAN'T TELL: "
                    + (
                        str(exc)
                        if type(exc) is ValueError
                        and str(exc).startswith("UNSUPPORTED")
                        else "unsupported input schema"
                    ),
                    key,
                )
                continue
            for loc in bad:
                report("UNSUPPORTED", "sample invalid on old definition", key, [loc])
            for w in witnesses:
                # An example file is an affected location only for the rule it actually violates.
                locations = [
                    q
                    for q in sr
                    if q["tool"] == key
                    and (
                        q["kind"] != "example"
                        or any(
                            q["file"] == saved["file"] and q["line"] == saved["line"]
                            for saved in w["saved"]
                        )
                    )
                ]
                report(
                    "BREAKING_CONTRACT",
                    "an old input fails the new schema",
                    key,
                    locations,
                    **w,
                    definition=digest(b["inputSchema"]),
                )
            if not witnesses:
                report(
                    "INPUT_CHANGED" if num else "UNSUPPORTED",
                    "CAN'T TELL: no rejecting input found",
                    key,
                    checked=num,
                    definition=digest(b["inputSchema"]),
                )
        for key in sorted(set(removed) | (old.keys() & ren.keys())):
            if key in new and not any(
                t in added
                for t in ([ren[key]] if isinstance(ren[key], str) else ren[key])
            ):
                continue
            loc = [x for x in sr if x["tool"] == key]
            alias = ren.get(key, [])
            alias = [alias] if isinstance(alias, str) else alias
            known = [t for t in alias if t in new]
            if key not in new:
                report(
                    "BREAKING_CONTRACT"
                    if not known
                    or any(
                        q["kind"] == "example"
                        or (
                            q["kind"] not in DENY
                            and cfg.get("policy_semantics", {})
                            .get(server, {})
                            .get(q["kind"])
                            == "literal"
                        )
                        for q in loc
                    )
                    else "REVIEW_ALIAS",
                    "name absent in complete candidate declaration",
                    key,
                    loc,
                    targets=known,
                    path="$.name",
                    example={"name": key},
                    comparison="membership, not execution",
                    old_valid=True,
                    new_valid=False,
                )
            restricted = [x for x in loc if x["kind"] in DENY]
            if restricted and not known:
                report(
                    "UNSUPPORTED",
                    "CAN'T TELL: no evidenced successor for restricted name",
                    key,
                    restricted,
                )
            for target in known:
                for q in restricted:
                    if any(
                        x["kind"] == q["kind"]
                        and x["file"] == q["file"]
                        and x["tool"] in ("*", target)
                        for x in sr
                    ):
                        continue
                    semantics = (
                        cfg.get("policy_semantics", {})
                        .get(server, {})
                        .get(q["kind"], "unknown")
                    )
                    if semantics == "alias-aware":
                        continue
                    literal = semantics == "literal"
                    report(
                        "PERMISSION_BYPASS" if literal else "UNSUPPORTED",
                        "literal restriction misses successor. Runtime access untested"
                        if literal
                        else "CAN'T TELL: review alternative name resolution in this client",
                        key,
                        [q],
                        target=target,
                        source=GITHUB
                        if key in builtins(server)
                        else "operator mapping",
                    )
        for q in sr:
            if (
                q["tool"] == "*"
                and q["kind"] in ("allow", "allowed-tools", "tools")
                and added
            ):
                report(
                    "PERMISSION_EXPANSION",
                    "wildcard now covers new names",
                    loc=[q],
                    added=added,
                )
            if q["kind"] == "toolsets":
                report(
                    "UNSUPPORTED",
                    "CAN'T TELL: toolset membership is server-specific",
                    q["tool"],
                    [q],
                )
            if (
                q["tool"] not in old
                and q["tool"] not in new
                and q["tool"] != "*"
                and q["kind"] != "toolsets"
            ):
                report(
                    "UNSUPPORTED",
                    "CAN'T TELL: reference absent from both manifests",
                    q["tool"],
                    [q],
                )
    return dict(files=r["files"], references=refs, comparisons=stats, findings=issues)


def incremental(result, base):
    seen = {i["id"] for i in base["findings"]}
    result["findings"] = [x for x in result["findings"] if x["id"] not in seen]
    return result
