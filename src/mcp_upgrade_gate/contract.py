"""Find directional counterexamples. A failed search is never proof of equivalence."""

import json
import re
from copy import deepcopy

from jsonschema import Draft7Validator, Draft202012Validator

from .core import digest

UNSUPPORTED = {
    "$ref",
    "$dynamicRef",
    "$recursiveRef",
    "format",
    "pattern",
    "patternProperties",
    "contentSchema",
    "contentEncoding",
    "contentMediaType",
    "$vocabulary",
}


def walk(s):
    if isinstance(s, dict):
        for k, v in s.items():
            if k in UNSUPPORTED:
                raise ValueError("UNSUPPORTED " + k)
            if k == "$schema" and v.rstrip("#") not in (
                "http://json-schema.org/draft-07/schema",
                "https://json-schema.org/draft/2020-12/schema",
            ):
                raise ValueError("UNSUPPORTED dialect")
            walk(v)
    elif isinstance(s, list):
        for v in s:
            walk(v)


def validator(s):
    walk(s)
    v = Draft7Validator if "draft-07" in s.get("$schema", "") else Draft202012Validator
    v.check_schema(s)
    return v(s)


def sample(s):
    if not isinstance(s, dict):
        return None
    if "const" in s:
        return s["const"]
    if s.get("enum"):
        return s["enum"][0]
    if s.get("oneOf") or s.get("anyOf"):
        return sample((s.get("oneOf") or s["anyOf"])[0])
    t = s.get("type", "object" if "properties" in s else "string")
    if isinstance(t, list):
        t = t[0]
    if t == "object":
        p = s.get("properties", {})
        return {n: sample(p.get(n, {})) for n in sorted(s.get("required", []))}
    if t == "array":
        return [sample(s.get("items", {}))] * min(64, s.get("minItems", 0))
    if t == "string":
        return "x" * min(512, s.get("minLength", 0))
    if t == "null":
        return None
    if t == "boolean":
        return False
    return s.get("minimum", s.get("exclusiveMinimum", -1) + 1)


def candidates(a, b, depth=0):
    if depth > 10 or not isinstance(a, dict):
        return
    if not isinstance(b, dict):
        b = {}
    seed = sample(a)
    yield seed
    for key in ["enum", "examples"]:
        yield from a.get(key, [])
    for key in ["default", "const"]:
        if key in a:
            yield a[key]
    for sub in a.get("anyOf", []) + a.get("oneOf", []):
        yield from candidates(sub, b, depth + 1)
    if isinstance(seed, dict):
        p = a.get("properties", {})
        for name in sorted(set(p) | set(b.get("properties", {}))):
            for v in candidates(
                p.get(name, {}), b.get("properties", {}).get(name, {}), depth + 1
            ):
                yield {**seed, name: v}
        if a.get("additionalProperties", True) is not False:
            yield {**seed, "extra": 0}
    if isinstance(seed, list):
        for n in [
            1,
            2,
            a.get("minItems", 0),
            b.get("maxItems", 0) + 1,
            b.get("minItems", 0) - 1,
        ]:
            if 0 <= n <= 64:
                yield [sample(a.get("items", {}))] * n
        for v in candidates(a.get("items", {}), b.get("items", {}), depth + 1):
            yield [v]
    for s in (a, b):
        for key in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
            if key in s:
                k = s[key]
                yield k
                yield k - 1
                yield k + 1
        for k in ("minLength", "maxLength"):
            if k in s and s[k] < 512:
                for n in (s[k] - 1, s[k], s[k] + 1):
                    yield "x" * max(n, 0)
    yield from ("", "x", 0, 1, -1, 0.5, None, True, False, [], {})


def path(keys):
    return "$" + "".join(
        "[" + str(k) + "]"
        if isinstance(k, int)
        else "." + k
        if re.fullmatch(r"[a-zA-Z_]\w*", k)
        else "[" + json.dumps(k) + "]"
        for k in keys
    )


def signature(e):
    keys = list(e.absolute_path)
    if e.validator == "required":
        keys.append(
            next(
                (
                    k
                    for k in e.validator_value
                    if e.message == repr(k) + " is a required property"
                ),
                "?",
            )
        )
    elif e.validator == "additionalProperties":
        extra = sorted(set(e.instance) - set(e.schema.get("properties", {})))
        if extra:
            keys.append(extra[0])
    return (path(keys), path(list(e.absolute_schema_path)), e.validator)


def reductions(x):
    if isinstance(x, (dict, list)):
        for k in sorted(x) if isinstance(x, dict) else range(len(x)):
            y = deepcopy(x)
            del y[k]
            yield y
            for v in reductions(x[k]):
                y = deepcopy(x)
                y[k] = v
                yield y
    elif isinstance(x, str) and x:
        yield ""
        if len(x) > 1:
            yield x[:1]
    elif type(x) in (float, int) and x:
        yield 0


def delta(a, b, examples=()):
    """One deletion-minimal input per discovered failing path. Never expose saved values."""
    va, vb = validator(a), validator(b)
    found = {}
    invalid = []
    seen = set()
    count = 0

    def fails(v, key):
        return va.is_valid(v) and any(signature(e) == key for e in vb.iter_errors(v))

    def test(v, location=None):
        nonlocal count
        if not isinstance(v, dict):
            return
        if not va.is_valid(v):
            if location:
                invalid.append(location)
            return
        count += 1
        for e in vb.iter_errors(v):
            sig = signature(e)
            f = found.setdefault(
                sig, {"path": sig[0], "rule": sig[1], "keyword": sig[2], "saved": []}
            )
            if location:
                f["saved"].append(location)
                continue
            if "example" in f:
                continue
            w = v
            while True:
                shorter = next((z for z in reductions(w) if fails(z, sig)), None)
                if shorter is None:
                    break
                w = shorter
            f.update(example=w, old_valid=True, new_valid=False)

    for v, location in examples:
        test(v, location)
    for v in candidates(a, b):
        if not isinstance(v, dict):
            continue
        h = digest(v)
        if h not in seen:
            seen.add(h)
            test(v)
    for v in found.values():
        if "example" not in v:
            v.update(old_valid=True, new_valid=False, redacted=True)
    return list(found.values()), invalid, count
