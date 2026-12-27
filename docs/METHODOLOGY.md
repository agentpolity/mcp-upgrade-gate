# MCP Upgrade Gate methodology

[Quick start](../README.md) · [Explorer](https://agentpolity.github.io/mcp-upgrade-gate/) · [Historical pairs](../evidence/RESULTS.md) · [Source notes](../evidence/SOURCES.md)

Start with a Git checkout to locate references. To test an upgrade, supply the approved and proposed tool lists for the same access profile. A package version alone can't establish what a server advertised to your account.

## Repository inputs

The default scan reads tracked working-tree files, including modified versions. It does not run commands it discovers. Outside Git it scans recognizable files under the requested directory. Symlinks are skipped. No user-home configuration or production logs are needed.

- Client JSON and JSONC/JSON5: `.mcp.json`, `.cursor/mcp.json`, `claude_desktop_config.json` use `mcpServers`. VS Code `.vscode/mcp.json` uses `servers`.
- Filters: Claude settings `permissions.allow` and `permissions.deny`, explicit `mcp__server__tool`, server wildcards, `--exclude-tools`, `--tools`, `--toolsets`, and selected MCP tool headers. Group membership is server-specific.
- Agent files: `.claude/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`, `.cursor/skills/*/SKILL.md`, `.github/agents/*.md`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`. Frontmatter uses `tools`, `allowed-tools` or `disallowed-tools`. A textual reference identifies a mention. Execution remains unknown.
- Package declarations in `package.json` and `pyproject.toml`. UNPINNED concerns the declared version. A lockfile, local resolver or wrapper may still pin the effective installation.
- Optional local calls in `examples.jsonl`, `calls.jsonl`, `history.jsonl`, MCP-prefixed equivalents or `.mcp-upgrade/*.jsonl`. Use `--calls path/to/another.jsonl` for a separate file. Each line can be `{"server":"inventory","tool":"lookup","arguments":{"region":"eu"}}` or `{"server":"inventory","params":{"name":"lookup","arguments":{}}}`. Never commit credentials. Saved inputs stay local and values are omitted from reports.

Without two comparable manifests the default scan reports version risks and references to recorded historical changes. Historical names and aliases in the bundled index provide leads only. A package name cannot identify the live tools available to a specific account. Missing evidence produces **INCOMPLETE** or **CAN'T TELL**. Pin a baseline to enable upgrade checks.

The bundled `demo` uses a simulated literal GitHub deny list, a reduced MongoDB schema and a fictional clock. The [terminal log](../evidence/terminal.log) includes all three blocks and seven warnings. The demo runs independently of the current repository.

For saved calls, use `uvx mcp-upgrade-gate --calls /path/to/another.jsonl`. The explicit file option is unavailable with `--base`. An example can show which saved line fails. The report separates generated counterexamples from private input values.

## Snapshot schema

Store a full `tools/list` result with a stable, non-sensitive scope label in `.mcp-upgrade/current/inventory.json`. The file stem must match the client server alias. Use a different scope if the endpoint, protocol, launch flags, workspace or granted access changes. Check every page and set complete only for a successful capture.

```json
{
  "complete": true,
  "scope": "local-inventory-read-v1",
  "serverInfo": {"version":"1.0.0"},
  "tools":[{"name":"lookup","description":"Look up a region","inputSchema":{"type":"object","properties":{"region":{"type":"string"}}}}]
}
```

The snapshot combines all pages of `tools/list` in one `tools` array. Save the object above without a JSON-RPC envelope. The example is a valid input to `capture --snapshot` in v0.1.0.

| Field | v0.1.0 behavior |
| --- | --- |
| `scope` | Use a nonempty label. It must match the import's `--scope` and match across the two snapshots being compared. |
| `complete`, `status`, `nextCursor` | `complete` must be the boolean `true`. Omit `status` or set it to `"ok"`. Omit `nextCursor` after the last page. A pending cursor prevents comparison. |
| `tools[]` | Provide a nonempty array. Each tool needs a unique nonempty string `name` and an object `inputSchema`. If present, `description` must be a string and `annotations` an object. |
| `serverInfo` | Optional on import. Keep the initialization object with its `version` to detect changed definitions under the same nonempty version. |
| `method` | Successful stdio captures add `"isolated stdio, profile-specific"`. A successful snapshot import preserves the supplied fields. |

### Approve the first snapshot

```sh
uvx mcp-upgrade-gate approve inventory
git add .mcp-upgrade/current/inventory.json .mcp-upgrade/baseline/inventory.json .mcp-upgrade/first/inventory.json
```

| Path under `.mcp-upgrade/` | Meaning |
| --- | --- |
| `current/inventory.json` | The candidate you refresh for an upgrade. |
| `baseline/inventory.json` | The last approved version used for compatibility checks. |
| `first/inventory.json` | The first pin retained across approvals to expose cumulative drift. |

Review and commit the three snapshots. Untracked snapshots won't enter a normal Git scan. To try a change, add `"required":["region"]` beside `"properties"` in the current `inputSchema`. Run `uvx mcp-upgrade-gate`. The old declaration accepts `{}` and the new one rejects it. Migrate callers and review the diff before approving again. Once approved, this example still reports drift from the first pin. Running `approve` without a server name explicitly approves all current manifests. Never approve from CI.

## Optional capture

Prefer a saved manifest. Import a normalized snapshot with a matching scope, or use the separate stdio command below with a **trusted, installed** standalone server. Both commands write the current snapshot. Review the printed status before approval.

```sh
uvx mcp-upgrade-gate capture inventory --scope local-inventory-read-v1 --snapshot /path/to/inventory.json
```

```sh
uvx mcp-upgrade-gate capture inventory --scope local-inventory-read-v1 --source ./src/server.ts --stdio /absolute/path/to/server
```

The collector only requests initialization and paged `tools/list`. It never calls tools or forwards credentials from your shell. It requires macOS `sandbox-exec` or Linux `bubblewrap` with working namespaces. The sandbox denies networking, uses a temporary home and exposes runtime and specified program paths. Do not pass secrets or run arbitrary third-party binaries. Use a dedicated isolated environment for untrusted software. The sandbox cannot protect you from hostile code.

Missing isolation, a startup failure, truncated pagination, repeated cursors, an empty list or a failed snapshot import can produce an incomplete candidate. Inspect the saved file even when `capture` exits `0`. It records the requested `scope`, `status: "INCOMPLETE"`, `complete: false`, `tools: []`, a `reason` and a `static` array. A scan warns and skips the affected comparison. Approval rejects that candidate.

With `--source`, the `static` entries can contain `name`, `line` and `syntax` for JS/TS `server.tool`, `registerTool` and Python `@mcp.tool` with literal names. The fallback cannot recover dynamic registrations or full schemas. Partial evidence cannot prove deletion.

## Policy and output

Use `.mcp-upgrade-gate.yaml` at the repository root. The example assumes a client with verified exact-string matching in two enforcement layers and alias resolution in another.

```yaml
added_tools: 5
list_tokens: 500
tool_tokens: 128
policy_semantics:
  inventory:
    deny: literal
    exclude: alias-aware
    disallowed-tools: literal
renames:
  inventory:
    lookup: [lookup_v2, lookup_batch]
ignore: []
```

The first three values are the default warning thresholds. They count newly added names, the increase in total tool-list tokens and growth in an individual existing tool, respectively. Reaching any threshold triggers a warning.

### Names and restrictions

- Specify `literal` only after checking that exact client and enforcement layer. With unknown matching semantics, inspect the rename manually. Use `alias-aware` only for a layer that actually resolves successors.
- `renames` maps an old name to a successor or a list of successors. The [GitHub alias map](https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go) and [migration PR](https://github.com/github/github-mcp-server/pull/1652) document the upstream transition. Client-side enforcement can differ.
- A removed name with a known transition normally gets `REVIEW_ALIAS`. A saved call or explicitly literal positive rule that still uses the missing name can also block. A wildcard allow rule that expands to new tools gets a warning.
- For a literal restriction, the gate looks for the mapped successor in the candidate, then checks for that name or a wildcard in the same file and restriction type. `PERMISSION_BYPASS` identifies the resulting coverage gap. It establishes neither runtime access nor a vendor vulnerability.
- Put complete finding IDs from a run in `ignore` to suppress them. Review policy changes separately.

| Signal | Meaning | Default |
|---|---|---|
| BREAKING_CONTRACT | An old-valid input fails the new declaration, or a name is gone from comparable complete lists without a known transition | Block |
| PERMISSION_BYPASS | An explicitly literal restriction misses a mapped successor | Block |
| CONTEXT_BLOAT / CACHE_BUST | Larger lists, tool growth or an ISO date-only description edit | Warn |
| SILENT_DRIFT | Same version with changed definitions, drift from the first pin, or a textual risk indicator | Warn |
| UNSUPPORTED / INCOMPLETE | Missing evidence, ambiguous scopes or unsupported logic | Warn, no inferred removal |

Warnings also include missing pins, reviewable aliases, changed outputs and changed descriptions. A text warning can flag zero-width characters, bidirectional controls, suspicious tags, long whitespace or a `readOnlyHint` that conflicts with a write verb. These heuristics cannot diagnose prompt injection. A mention in a file cannot establish use, reachability or effective access.

| Exit | Meaning |
| --- | --- |
| `0` | No unsuppressed blocks. Incomplete comparisons may still be present. |
| `1` | At least one unsuppressed blocking finding. |
| `2` | Operational error, such as an unreadable Git base. |

### JSON and SARIF 2.1.0

Use `--json` to write the scan report to stdout. Its top-level keys are `files`, `references`, `comparisons` and `findings`. The [explorer dataset](leaderboard.json) is a separate historical data file. The following demo writes both report formats and a Markdown job summary. Expect exit `1` from the simulated blocks.

```sh
uvx --from 'mcp-upgrade-gate==0.1.0' mcp-upgrade-gate --json --sarif gate.sarif --summary gate.md demo > gate.json
```

`gate.sarif` has `version: "2.1.0"` and a single run with `runs[0].tool.driver.name` set to `MCP Upgrade Gate`. Each reported finding produces one entry in `runs[0].results`. An empty scan result yields `results: []`.

| Field within each SARIF result | Source in the corresponding JSON finding |
| --- | --- |
| `ruleId` | `code` |
| `level` | `error` for `BREAKING_CONTRACT` and `PERMISSION_BYPASS`, otherwise `warning`, including `INCOMPLETE` |
| `message.text` | `reason` followed by one space and the tool name, or an empty suffix when the name is absent |
| `partialFingerprints["mcpUpgradeGate/v1"]` | `id`, the 20-character finding fingerprint |
| `locations[0].physicalLocation.artifactLocation.uri` | `file`, the primary path |
| `locations[0].physicalLocation.region.startLine` | `line`, the one-based starting line |

SARIF carries one location per finding. Match the fingerprint to `findings[].id` in the same scan for additional locations, saved-call references, counterexamples and failing schema paths when available. With `--base`, both formats include only findings whose IDs were absent from the base scan. The CLI neither uploads reports nor posts review comments.

## Canonicalization and counterexamples

The comparison hashes (`old`, `new` and, when available, `initial`) use SHA-256 over the [RFC 8785 (JCS)](https://www.rfc-editor.org/rfc/rfc8785) bytes of the tool array sorted by name. Snapshot metadata such as `serverInfo.version` is outside that array. The 16-character digest prefix printed by `approve` covers the entire canonical snapshot, including metadata. Duplicate JSON keys and unsafe integers are rejected. Historical digest verification preserves the original tool array order.

The checker tests a finite set of typed inputs against both schemas. A counterexample must pass the old declaration and fail the new one. The reducer keeps the same failing rule and tries deletions and smaller scalars. A minimal example is one that none of those tested reductions could shrink further. An absent counterexample cannot prove equivalence.

Inputs default to JSON Schema draft 2020-12, with explicit draft 7 support. Unresolved references, format checks, regex and unsupported dialects cannot silently establish compatibility. Complex schemas can contain untested paths. Values seen only in private calls are redacted.

## Token counts and historical coverage

Sum `o200k_base` tokens for each compact UTF-8 JSON object containing `name`, `description` and `inputSchema`. The secondary count uses HISTOR's `input_schema` spelling. JSON member order can affect tokenization even when canonical digests match. A date-only description change suggests possible cache invalidation. Neither token counts nor those warnings measure provider bills or observed cache misses.

The [leaderboard](leaderboard.json) separates 12 digest-verified HISTOR pairs, three documented migrations and three controls. Seven earlier lists were reconstructed and accepted only when the recorded digest matched. Nine of 11 available archive cost comparisons matched exactly. See [the Chrome and Azure discrepancies](../evidence/SOURCES.md) for the two different totals. The selection cannot estimate an ecosystem failure rate. The illustrated repository paths are simulated.

## Pull requests

Pin a reviewed full commit in production. The Action uses uvx with an exact project version. It creates one Job Summary and a runner-local `$RUNNER_TEMP/mcp-upgrade-gate.sarif`. No PR comments. Use `uvx mcp-upgrade-gate --base <full-commit-sha>` for the same incremental comparison locally. The base revision owns the policy and baseline. New findings are identified by stable IDs rather than line numbers. Never run untrusted PR code with repository secrets.

## Offline installation

First-time dependency installation may need internet access. The CLI bundles `o200k_base` data and never downloads a tokenizer at runtime. For a persistent install with uv, use `uv tool install mcp-upgrade-gate`. In a consumer checkout, run `mcp-upgrade-gate`.

For an air-gapped machine, bring the distribution wheel and all dependency wheels for the target Python and platform. Install from the wheelhouse with pip.

```sh
python -m pip install --no-index --find-links ./wheelhouse mcp-upgrade-gate
```

If dependencies are already cached, run the wheel directly.

```sh
uvx --offline --from /path/to/the.whl mcp-upgrade-gate
```

Provide the `wheelhouse` input to install from trusted local wheels with indexes and networking disabled for uvx. Include this distribution and all dependencies for Python 3.12 and the runner platform. GitHub Actions, setup-uv and Python must be available independently. The default installation can contact the package registry. Scanning stays local.

## Build and inspect

```sh
uv sync --frozen
uv run --frozen pytest -q
uv run --frozen python scripts/recheck.py
uv build --no-sources
```

The explorer embeds its data and can be opened locally or deployed from `docs/` with the Pages workflow. Keep `assets/brand/` beside the page for the header and icons, and the wheel and JSON beside it for downloads. The two-field form creates a local draft. Opening and submitting a public issue are separate, explicit actions.

[Release guide](../RELEASING.md) · [Contributing](../CONTRIBUTING.md) · [Security](../SECURITY.md) · [Attribution](../NOTICE) · [Data corrections](https://github.com/agentpolity/mcp-upgrade-gate/issues/new?template=data-correction.yml)
