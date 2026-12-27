"""No networking. Tool manifests are untrusted data, never executable code."""

import base64
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import rfc8785

DATA = Path(__file__).parent / "data"


def digest(obj):
    return hashlib.sha256(rfc8785.dumps(obj)).hexdigest()


def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out


def loads(b):
    d = json.loads(b, object_pairs_hook=unique)
    digest(d)
    return d


@lru_cache(1)
def tokenizer():
    # Construct directly. No tiktoken plugin / get_encoding() cache miss can fetch a BPE.
    from tiktoken import Encoding

    b = (DATA / "o200k_base.tiktoken").read_bytes()
    if (
        hashlib.sha256(b).hexdigest()
        != "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
    ):
        raise ValueError("o200k_base data mismatch")
    ranks = {
        base64.b64decode(k): int(n)
        for k, n in (line.split() for line in b.splitlines())
    }
    pattern = (DATA / "o200k_pattern.txt").read_text().rstrip("\n")
    return Encoding(
        "offline-o200k", pat_str=pattern, mergeable_ranks=ranks, special_tokens={}
    )


def tokens(t, histor=False):
    obj = {
        "name": t["name"],
        "description": t.get("description") or "",
        "input_schema" if histor else "inputSchema": t.get("inputSchema")
        or {"type": "object"},
    }
    return len(
        tokenizer().encode_ordinary(
            json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        )
    )


def inspect_text(t):
    desc = t.get("description") or ""
    flags = []

    def strs(a):
        if isinstance(a, str):
            yield a
        elif isinstance(a, dict):
            for k, v in a.items():
                yield k
                yield from strs(v)
        elif isinstance(a, list):
            for v in a:
                yield from strs(v)

    text = "\n".join(strs(t))
    for key, pat in [
        ("invisible", r"[\u200b-\u200f\u2060\ufeff]"),
        ("bidi", r"[\u202a-\u202e\u2066-\u2069]"),
        ("markup", r"<\s*/?\s*(?:important|system)\b[^>]*>"),
        ("padding", r" {40,}"),
    ]:
        if re.search(pat, text, re.I):
            flags.append(key)
    if (t.get("annotations") or {}).get("readOnlyHint") is True and re.search(
        r"\b(?:delete|write|send)(?:s|ing)?\b",
        desc + " " + t["name"].replace("_", " "),
        re.I,
    ):
        flags.append("readOnlyHint vs write verb")
    return flags


def stamp(a, b):
    pat = r"(?<!\d)\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:?\d\d)?)?(?!\d)"

    def norm(t):
        return {**t, "description": re.sub(pat, "<date>", t.get("description", ""))}

    return a.get("description") != b.get("description") and digest(norm(a)) == digest(
        norm(b)
    )


def manifest(x):
    if not isinstance(x, dict):
        raise ValueError("expected object")
    if (
        x.get("complete") is not True
        or x.get("nextCursor")
        or x.get("status", "ok") != "ok"
        or not x.get("scope")
    ):
        raise ValueError(
            "INCOMPLETE: need complete=true, stable scope and no remaining cursor"
        )
    if not x.get("tools") or not isinstance(x.get("tools"), list):
        raise ValueError("missing tools array")
    d = {}
    for t in x["tools"]:
        n = t["name"]
        if (
            not isinstance(n, str)
            or not n
            or n in d
            or not isinstance(t.get("inputSchema"), dict)
            or not isinstance(t.get("description", ""), str)
            or not isinstance(t.get("annotations", {}), dict)
        ):
            raise ValueError("INCOMPLETE: invalid or duplicate tool")
        d[n] = t
    digest(x)
    return d


def canonical(x):
    return digest(sorted(manifest(x).values(), key=lambda t: t["name"]))
