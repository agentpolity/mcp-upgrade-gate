# MCP Upgrade Gate

Catch breaking MCP server upgrades at the exact file and line.

[![CI](https://github.com/agentpolity/mcp-upgrade-gate/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/agentpolity/mcp-upgrade-gate/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/mcp-upgrade-gate)](https://pypi.org/project/mcp-upgrade-gate/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

[Live Explorer](https://agentpolity.github.io/mcp-upgrade-gate/) · [Leaderboard JSON](docs/leaderboard.json) · [Methodology](docs/METHODOLOGY.md) · [Data Corrections](https://github.com/agentpolity/mcp-upgrade-gate/issues/new?template=data-correction.yml)

A tool gets renamed. Which deny rule still uses the old name?
Here's an excerpt from the [demo run](evidence/terminal.log) against a simulated consumer repo.

```text
BLOCK PERMISSION_BYPASS  .claude/settings.json:4  github/run_workflow  literal restriction misses successor. Runtime access untested  [1fc0eb12240fee481a27]
  successor: actions_run_trigger
BLOCK BREAKING_CONTRACT  .claude/skills/release/SKILL.md:2  mongodb/create-index  an old input fails the new schema  [5cacfccf398b0230a46b]
  $.definition  old ✓  new ✗  {"collection": "", "connectionId": "", "database": "", "definition": []}
  rule $.properties.definition.minItems
  saved call examples.jsonl:1
  also .github/agents/triage.md:3
3 blocking · 7 warnings. Not a security guarantee.
```

<!-- gate:install -->
Try it with [uv](https://docs.astral.sh/uv/) and Python 3.11+.

```sh
uvx mcp-upgrade-gate demo
```
<!-- /gate:install -->

**Exit 1 is intentional.** The demo includes a literal deny list and a reduced MongoDB schema.
It never starts a server. The first install may need network access. Checks run offline.

[![Dark explorer showing the MongoDB create-index change and a failing input](evidence/desktop_dark.png)](https://agentpolity.github.io/mcp-upgrade-gate/)

MongoDB 3.5.0 and 3.6.0 both list 27 tools. The newer `create-index` schema requires exactly one entry in `definition`.
[Inspect all 12 historical pairs](evidence/RESULTS.md).

## GitHub Actions

Save this as `.github/workflows/mcp-upgrade-gate.yml`.
<!-- gate:action -->
For production, pin the Action to a reviewed full commit SHA.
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

The Action reports new findings against the PR base, using the base policy and approved snapshots.
It writes one job summary and a runner-local SARIF file. It posts no PR comments.
For an air-gapped runner, see [offline installation](docs/METHODOLOGY.md#offline-installation).

## What it checks

| Signal | What triggered it | Default |
| --- | --- | --- |
| `BREAKING_CONTRACT` | The new schema rejects a previously valid input, or a tool disappears without a known successor. | Block |
| `PERMISSION_BYPASS` | A restriction configured as literal misses a mapped successor. | Block |
| `CONTEXT_BLOAT` | A tool or the whole list crosses a growth threshold. | Warn |
| `CACHE_BUST` | Only a date changed in the description. | Warn |
| `SILENT_DRIFT` | Definitions changed at the same version, diverged from the first pin, or contain suspicious text. | Warn |
| `INCOMPLETE` / `UNSUPPORTED` | The evidence or schema logic doesn't support a conclusion. | Warn |

A block returns `1`. Warnings alone return `0`. An operational error returns `2`.
[Policy examples and thresholds](docs/METHODOLOGY.md#policy-and-output) explain when an alias warrants a block.

## Upgrade workflow

**1. Find references.** Run this in your consumer Git checkout.

```sh
uvx mcp-upgrade-gate
```

The scanner reads tracked client configs, filters, Skills, instructions, package declarations and [saved calls](docs/METHODOLOGY.md#repository-inputs).
A fresh checkout can reveal unpinned versions before you have any snapshots.

**2. Pin the version you trust.** For a server named `inventory`, save a complete [`tools/list` snapshot](docs/METHODOLOGY.md#snapshot-schema) as `.mcp-upgrade/current/inventory.json`.

```sh
uvx mcp-upgrade-gate approve inventory
git add .mcp-upgrade/current/inventory.json .mcp-upgrade/baseline/inventory.json .mcp-upgrade/first/inventory.json
```

Review and commit those three files. The first pin survives later approvals.

**3. Test the upgrade.** Replace only the current snapshot with one captured under the same scope.
Run the scan again and inspect the failing input and every referenced line.

```sh
uvx mcp-upgrade-gate --json
```

Migrate callers and check policy changes before approving a new baseline. Keep approval out of CI.

## How it compares

| Project | Question it helps answer |
| --- | --- |
| [Snyk Agent Scan](https://github.com/snyk/agent-scan) | What security risks are present in configured agents, tools and skills? |
| [mcpdiff](https://github.com/samlader/mcpdiff) | What changed between two MCP server interfaces? |
| [HISTOR](https://github.com/alexar76/histor) | What did a server advertise at a particular point in time? |
| MCP Upgrade Gate | Which file, filter or saved call in my repository is affected by that change? |

## Scope & limitations

- Checks use local declarations and examples. No model, API key, telemetry or account is required.
- Missing or mismatched snapshots yield `INCOMPLETE` for the affected comparison. The gate won't infer deletion.
- A literal mismatch identifies a rule to review. Runtime authorization and prompt injection are outside scope.
- A passing scan can miss unsupported schema paths. Token deltas estimate presentation cost.
  See [how the checks work](docs/METHODOLOGY.md) and [historical evidence](evidence/SOURCES.md).

## Licensing & Open-Core

The local engine, single-repository CLI and Action are [Apache-2.0](LICENSE).
The CLI stays offline, account-free and telemetry-free. Any future paid multi-repository governance, live rule subscriptions or enterprise approvals will be separate and optional.
Derived historical data is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Keep the [NOTICE](NOTICE) and indicate changes. Third-party terms and the [trademark policy](TRADEMARKS.md) apply.
[Contributions](CONTRIBUTING.md) use [DCO 1.1](https://developercertificate.org/) sign-off without a CLA.
