# MCP Upgrade Gate

See which saved calls, tool filters and agent instructions are exposed to an MCP upgrade. All checks run locally. No API keys, telemetry, account, model or hosted scanner.

**[agentpolity/mcp-upgrade-gate](https://github.com/agentpolity/mcp-upgrade-gate)** · [Leaderboard](https://agentpolity.github.io/mcp-upgrade-gate/) · [Offline explorer](docs/index.html) · [Recorded cases](evidence/RESULTS.md) · [Raw data](docs/leaderboard.json) · [Example run](evidence/terminal.log)

![Local explorer with a MongoDB example](evidence/desktop_dark.png)

## Try it

<!-- gate:install -->
**Pre-release** · From the downloaded source directory with Python 3.11+ and uv, run

```sh
uvx --from ./docs/mcp_upgrade_gate-0.1.0-py3-none-any.whl mcp-upgrade-gate demo
```
<!-- /gate:install -->

The demo deliberately exits **1**. It reads a built-in fixture including a reduced MongoDB schema, a fictional clock and a simulated **literal** GitHub deny list. It never launches a server. To install once, run `uv tool install .` from this directory. In a consumer Git checkout:

```sh
mcp-upgrade-gate
```

First-time dependency installation can require internet access. The CLI includes its o200k_base data and never fetches a tokenizer at runtime. For an air-gapped machine, bring the wheel and its dependency wheels for the target platform. Install with `python -m pip install --no-index --find-links ./wheelhouse mcp-upgrade-gate`. Alternatively, run `uvx --offline --from /path/to/the.whl mcp-upgrade-gate` with dependencies already cached.

### What a fresh checkout can tell you

The default scan reads tracked working-tree files, including modified versions. It does not run commands it discovers. Outside Git it scans recognizable files under the requested directory. Symlinks are skipped. No user-home configuration or production logs are needed.

- Client JSON and JSONC/JSON5: `.mcp.json`, `.cursor/mcp.json`, `claude_desktop_config.json` use `mcpServers`. VS Code `.vscode/mcp.json` uses `servers`.
- Filters: Claude settings `permissions.allow` and `permissions.deny`, explicit `mcp__server__tool`, server wildcards, `--exclude-tools`, `--tools`, `--toolsets`, and selected MCP tool headers. Group membership is server-specific.
- Agent files: `.claude/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`, `.cursor/skills/*/SKILL.md`, `.github/agents/*.md`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`. Frontmatter uses `tools`, `allowed-tools` or `disallowed-tools`. Text references are evidence of a mention, not proof of execution.
- Package declarations in `package.json` and `pyproject.toml`. UNPINNED concerns the declared version. A lockfile, local resolver or wrapper may still pin the effective installation.
- Optional local calls in `examples.jsonl`, `calls.jsonl`, `history.jsonl`, MCP-prefixed equivalents or `.mcp-upgrade/*.jsonl`. Use `--calls path/to/another.jsonl` for a separate file. Each line can be `{"server":"inventory","tool":"lookup","arguments":{"region":"eu"}}` or `{"server":"inventory","params":{"name":"lookup","arguments":{}}}`. Never commit credentials. Saved inputs stay local and values are omitted from reports.

Without two comparable manifests the default scan reports version risks and references to recorded historical changes. Historical names and aliases in the bundled index provide leads only. A package name cannot identify the live tools available to a specific account. Missing evidence produces **INCOMPLETE** or **CAN'T TELL**. Pin a baseline to enable upgrade checks.

### Establish the trust boundary

Store a full tools/list result with a stable, non-sensitive scope label in `.mcp-upgrade/current/inventory.json`. The file stem must match the client server alias. Use a different scope if the endpoint, protocol, launch flags, workspace or granted access changes. Check every page and set complete only for a successful capture.

```json
{
  "complete": true,
  "scope": "local-inventory-read-v1",
  "serverInfo": {"version":"1.0.0"},
  "tools":[{"name":"lookup","description":"Look up a region","inputSchema":{"type":"object","properties":{"region":{"type":"string"}}}}]
}
```

```sh
mcp-upgrade-gate approve inventory
```

This writes the approved baseline and preserves the first pin. Review and commit both pins. Replace only the current file in the next upgrade. Try adding `"required":["region"]` to the input schema, then run `mcp-upgrade-gate`. The old declaration accepts `{}`, the new one rejects it. After reviewing the change and migrating dependent callers, approve again. Running `approve` without a name explicitly approves all current manifests. Never approve from CI.

### Optional capture

Prefer a saved manifest. Pass a pre-normalized snapshot in the format above with `capture NAME --scope PROFILE --snapshot FILE`. For local discovery, explicitly provide a **trusted, installed** standalone server and, optionally, an AST fallback file.

```sh
mcp-upgrade-gate capture inventory --scope local-read --source ./src/server.ts --stdio /absolute/path/to/server
```

The collector only requests initialization and paged tools/list. It does not call tools or use credentials from your shell. It requires macOS sandbox-exec or Linux bubblewrap with working namespaces. The sandbox denies networking, uses a temporary home and exposes runtime and specified program paths. Do not pass secrets or run arbitrary third-party binaries. Use a dedicated isolated environment for untrusted software. This is not a security boundary for hostile code. On missing isolation, failure, truncated pagination, repeated cursors or an empty list, the candidate becomes INCOMPLETE. A supplied source file can still yield static names and line numbers for JS/TS `server.tool`, `registerTool` and Python `@mcp.tool` with literal names. Dynamic registrations and full schemas are not inferred. Partial evidence cannot prove deletion.

## Policy and output

Example `.mcp-upgrade-gate.yaml` for an application **known** to compare exact strings:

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

Specify `literal` only when verified for that exact client and enforcement layer. Absent a known behavior, renamed restrictions require review. The [GitHub mapping](https://github.com/github/github-mcp-server/pull/1652) does not establish whether a particular client resolves aliases. A PERMISSION_BYPASS means the named literal rule no longer covers a declared successor. It does **not** establish actual access or a vendor vulnerability. Wildcard expansion is a warning. Put complete finding IDs from a run in `ignore` to suppress them. Keep policy changes separately reviewed.

| Signal | Meaning | Default |
|---|---|---|
| BREAKING_CONTRACT | An old-valid input fails the new declaration, or a name is gone from comparable complete lists without a known transition | Block |
| PERMISSION_BYPASS | An explicitly literal restriction misses a mapped successor | Block |
| CONTEXT_BLOAT / CACHE_BUST | Larger lists, tool growth or an ISO date-only description edit | Warn |
| SILENT_DRIFT | Same version with changed definitions, drift from the first pin, or a textual risk indicator | Warn |
| UNSUPPORTED / INCOMPLETE | Missing evidence, ambiguous scopes or unsupported logic | Warn, no inferred removal |

Warnings also include missing pins, reviewable aliases, changed outputs and changed descriptions. These checks report risk signals, not a safety guarantee. Exit 0 means no unsuppressed blocking findings. Exit 1 means a block. Exit 2 indicates an operational error such as an unreadable Git base. `--json` contains the complete review data. `--sarif FILE` and `--summary FILE` write CI outputs. No review comments or uploads are made.

JSON identity uses RFC 8785 and SHA-256. Manifest tools are sorted by name first. The check refuses duplicate JSON keys and unsafe integers. It tests a finite set of typed inputs and reduces successful counterexamples along the same failing rule. Minimal means no further tested deletion or scalar reduction preserves that failure. Input schemas default to draft 2020-12, with explicit draft 7 support. Unresolved references, format checks, regex and unsupported dialects are not silently accepted. No witness does not prove equivalence. Complex schemas can have untested paths. Values seen only in private calls are redacted.

Tokens are summed per compact UTF-8 JSON tool using o200k_base. Primary uses name, description and inputSchema. The secondary count uses HISTOR's input_schema spelling. The number is a reproducible presentation cost, not a provider invoice or observed cache miss.

## Pull requests

<!-- gate:action -->
**After publication only.** The example targets the planned `v0.1.0` tag. Until it and the package are public, [our CI](.github/workflows/ci.yml) exercises a local Action and wheelhouse.
<!-- /gate:action -->

```yaml
name: MCP Upgrade Gate
on: [pull_request]
permissions: {contents: read}
jobs:
  gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with: {fetch-depth: 0, persist-credentials: false}
      - uses: agentpolity/mcp-upgrade-gate@v0.1.0
```

Pin a reviewed full commit in production. The Action uses uvx with an exact project version. It creates one Job Summary and a runner-local `$RUNNER_TEMP/mcp-upgrade-gate.sarif`. No PR comments. Use `--base <full-commit-sha>` for the same incremental comparison locally. The base revision owns the policy and baseline. New findings are identified by stable IDs rather than line numbers. Never run untrusted PR code with repository secrets.

Provide the `wheelhouse` input to install from trusted local wheels with indexes and networking disabled for uvx. Include this distribution and all dependencies for Python 3.12 and the runner platform. GitHub Actions, setup-uv and Python must be available independently. The default installation can contact the package registry. Scanning stays local.

## Build and inspect

```sh
uv sync --frozen
uv run --frozen pytest -q
uv run --frozen python scripts/recheck.py
uv build --no-sources
```

Maintainers run `python3 scripts/switch_to_public_release.py` after verifying the first PyPI release. The script checks PyPI before changing the README or the explorer.

[Release guide](RELEASING.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Data corrections](https://github.com/agentpolity/mcp-upgrade-gate/issues/new?template=data-correction.yml)

Open `docs/index.html` directly or deploy `docs/` via the Pages workflow. The data is embedded. Keep the wheel and JSON next to the page for downloads. The two-field feedback form creates a local draft. Opening and submitting a public issue are separate, explicit actions.

## Licensing & Architecture

The single-repository CLI, single-repository GitHub Action and local deterministic engine are open source under [Apache-2.0](LICENSE). We use [DCO 1.1](https://developercertificate.org/) with a `Signed-off-by:` trailer on contributions. No CLA is required.

The derived historical dataset in `docs/leaderboard.json`, its embedded copy and the bundled historical index are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Preserve the [NOTICE](NOTICE) and indicate changes. Third-party materials retain their original terms. See [sources and limitations](evidence/SOURCES.md) and [trademark policy](TRADEMARKS.md).

The CLI will remain local, offline, account-free and telemetry-free. Any future team-wide multi-repository governance, real-time rule subscriptions or enterprise approvals will live in a separate commercial product. None is required by this tool.
