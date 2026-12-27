# Historical MCP changes · 2026-12-27

12 digest-verified tool-set pairs, 3 documented migrations and 3 separate controls. A selected comparison, not a failure rate. No live tool calls. References are simulated.

Tool counts compare successful lists. Token counts sum compact name, description and inputSchema objects with o200k_base. Archive Δ links to the published HISTOR count using input_schema. Reconstructed old JSON can have different member order with the same JCS hash, affecting local serialization. See Chrome and Azure. Dashes mark unavailable measurements. Static required-field checks do not enter the totals.

## Measured

| Server | Before → after | Tools | Archive Δ | Local tokens | Local Δ | Evidence | Links |
|---|---|---:|---:|---:|---:|---|---|
| MongoDB | 3.5.0 → 3.6.0 | 27→27 | 90 | 14608→14698 | +90 | One index definition per call | [History](https://histor.modelmarket.dev/s/98388baf698e7bff) · [Upstream](https://github.com/mongodb-js/mongodb-mcp-server) · [Before](https://registry.npmjs.org/mongodb-mcp-server/3.5.0) · [After](https://registry.npmjs.org/mongodb-mcp-server/3.6.0) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/391079/cost) |
| Vercel Next.js DevTools | 0.4.0 → 0.4.2 | 4→4 | 277 | 1315→1592 | +277 | String arguments become an object | [History](https://histor.modelmarket.dev/s/5be23e2ba327d12e) · [Upstream](https://github.com/vercel/next-devtools-mcp) · [Before](https://registry.npmjs.org/next-devtools-mcp/0.4.0) · [After](https://registry.npmjs.org/next-devtools-mcp/0.4.2) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/220649/cost) |
| Chrome DevTools | 1.16.0 → 1.17.0 | 37→38 | 345 | 7588→7932 | +344 | A selector no longer fits the schema | [History](https://histor.modelmarket.dev/s/e50c44b0483a5e32) · [Upstream](https://github.com/ChromeDevTools/chrome-devtools-mcp) · [Before](https://registry.npmjs.org/chrome-devtools-mcp/1.16.0) · [After](https://registry.npmjs.org/chrome-devtools-mcp/1.17.0) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/412049/cost) |
| Sentry | 4.8.0 → 4.9.0 | 79→86 | 6116 | 33213→39329 | +6116 | Seven extra tools in one step | [History](https://histor.modelmarket.dev/s/739e05edd19d3a6f) · [Upstream](https://github.com/getsentry/toolkit) · [Before](https://registry.npmjs.org/@sentry/mcp-server/4.8.0) · [After](https://registry.npmjs.org/@sentry/mcp-server/4.9.0) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/430789/cost) |
| Microsoft Azure DevOps | 2.11.0 → 2.11.1 | 44→44 | -268 | 17120→16981 | -139 | 44 tools, all 44 declarations changed | [History](https://histor.modelmarket.dev/s/a4840dbb1e1b43a5) · [Upstream](https://github.com/microsoft/azure-devops-mcp) · [Earlier incident](https://github.com/microsoft/azure-devops-mcp/issues/1448) · [Before](https://registry.npmjs.org/@azure-devops/mcp/2.11.0) · [After](https://registry.npmjs.org/@azure-devops/mcp/2.11.1) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/213496/cost) |
| Microsoft Playwright | 0.0.87 → 0.0.88 | 25→25 | 5 | 4066→4071 | +5 | Same call, a different history window | [History](https://histor.modelmarket.dev/s/b8f571a8d1584820) · [Upstream](https://github.com/microsoft/playwright-mcp) · [Release notes](https://github.com/microsoft/playwright-mcp/releases/tag/v0.0.88) · [Before](https://registry.npmjs.org/@playwright/mcp/0.0.87) · [After](https://registry.npmjs.org/@playwright/mcp/0.0.88) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/421306/cost) |
| Supabase | 0.22.0 → 0.23.0 | 37→37 | 90 | 7025→7115 | +90 | Deprecation guidance changed | [History](https://histor.modelmarket.dev/s/6ac2e4c420ca0197) · [Upstream](https://github.com/supabase/mcp) · [Before](https://registry.npmjs.org/@supabase/mcp-server-supabase/0.22.0) · [After](https://registry.npmjs.org/@supabase/mcp-server-supabase/0.23.0) · [Archive token receipt](https://histor.modelmarket.dev/api/v1/changes/1028336/cost) |
| Cloudflare Docs | 0.4.13 → 0.4.14 | 2→2 | 0 | 251→251 | +0 | An output field stops being required | [History](https://histor.modelmarket.dev/s/58a411224c6bf352) · [Upstream](https://github.com/cloudflare/mcp-server-cloudflare) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/22945/cost) |
| Notion | 2.5.2 → 2.7.0 | 24→24 | — | 17161→17161 | +0 | A control with the same digest | [History](https://histor.modelmarket.dev/s/65c2bbe9eabc25f8) · [Upstream](https://github.com/makenotion/notion-mcp-server) · [Before](https://registry.npmjs.org/@notionhq/notion-mcp-server/2.5.2) · [After](https://registry.npmjs.org/@notionhq/notion-mcp-server/2.7.0) |
| AWS Labs OSCAL | 0.11.0 → 0.12.0 | 22→22 | 5 | 4652→4657 | +5 | Revised guidance on fact lookup | [History](https://histor.modelmarket.dev/s/967c298be69caf12) · [Upstream](https://github.com/awslabs/mcp-server-for-oscal) · [Before](https://pypi.org/pypi/mcp-server-for-oscal/0.11.0/json) · [After](https://pypi.org/pypi/mcp-server-for-oscal/0.12.0/json) · [Archive token receipt](https://histor.modelmarket.dev/api/v1/changes/1045462/cost) |
| MCP Filesystem | 2.5.0 → 2.6.0 | 18→18 | 93 | 3446→3539 | +93 | Four changed definitions | [History](https://histor.modelmarket.dev/s/6d6053538fc22d22) · [Upstream](https://github.com/modelcontextprotocol/servers) · [Before](https://registry.npmjs.org/@modelcontextprotocol/server-filesystem/2.5.0) · [After](https://registry.npmjs.org/@modelcontextprotocol/server-filesystem/2.6.0) · [Archive token receipt](https://histor.modelmarket.dev/api/v1/changes/1050764/cost) |
| MCP Memory | 2.2.3 → 2.2.4 | 9→9 | 54 | 1769→1823 | +54 | All-or-nothing behavior is documented | [History](https://histor.modelmarket.dev/s/b785420c647569d3) · [Upstream](https://github.com/modelcontextprotocol/servers) · [Before](https://registry.npmjs.org/@modelcontextprotocol/server-memory/2.2.3) · [After](https://registry.npmjs.org/@modelcontextprotocol/server-memory/2.2.4) · [Archive token receipt](https://histor.modelmarket.dev/log/api/v1/changes/421320/cost) |

## Static

| Server | Before → after | Tools | Archive Δ | Local tokens | Local Δ | Evidence | Links |
|---|---|---:|---:|---:|---:|---|---|
| GitHub Actions tools | 9bf5076f3 → 3c53687eb | — | — | — | — | A new name needs a policy review | [Old declaration](https://github.com/github/github-mcp-server/blob/9bf5076f3ceb10b833152f8489174100eaaff005/pkg/github/actions.go#L253-L283) · [New declaration](https://github.com/github/github-mcp-server/blob/3c53687eb35a5fe880df9f2efbf11abe9a99388c/pkg/github/actions.go#L510-L556) · [Alias map](https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go) · [Alias PR](https://github.com/github/github-mcp-server/pull/1652) · [Client caveat](https://github.com/github/github-mcp-server/blob/main/docs/tool-renaming.md) |
| Stripe MCP | 0.2.5 → 0.3.4 | — | — | — | — | A tool filter changed ownership | [Before](https://registry.npmjs.org/@stripe/mcp/-/mcp-0.2.5.tgz) · [After](https://registry.npmjs.org/@stripe/mcp/-/mcp-0.3.4.tgz) · [Upstream](https://github.com/stripe/ai) |
| Linear MCP | 2025-05-01 → 2026-02-05 | — | — | — | — | The old /sse endpoint was deprecated | [Launch](https://linear.app/changelog/2025-05-01-mcp) · [Migration](https://linear.app/changelog/2026-02-05-linear-mcp-for-product-management) · [Current docs](https://linear.app/docs/mcp) |

## Controls

| Server | Before → after | Tools | Archive Δ | Local tokens | Local Δ | Evidence | Links |
|---|---|---:|---:|---:|---:|---|---|
| PartsTable | 1.0.0 → 1.0.0 | 5→5 | — | 905→905 | +0 | A one-day edit changes the prefix | [History](https://histor.modelmarket.dev/s/2d7db3306d4a9f68) · [Snapshot](https://histor.modelmarket.dev/datasets/2026-12-21/manifest.json) · [Event](https://histor.modelmarket.dev/api/v1/changes/1000016) |
| Benefits City | 0.4.0 → 0.4.0 | 12→12 | — | 1328→1589 | +261 | An enum shrank at 0.4.0 | [History](https://histor.modelmarket.dev/s/9b8fced1f4134db4) · [Snapshot](https://histor.modelmarket.dev/datasets/2026-12-21/manifest.json) · [Event](https://histor.modelmarket.dev/api/v1/changes/1000385) |
| Shugra | 0.1.0 → 0.1.0 | 4→4 | — | 691→693 | +2 | A game ID left the enum | [History](https://histor.modelmarket.dev/s/6fe6063b84a43c06) · [Snapshot](https://histor.modelmarket.dev/datasets/2026-12-21/manifest.json) · [Event](https://histor.modelmarket.dev/api/v1/changes/1000211) |

## Receipts

All schemas below are declarative. The downloadable [JSON](../docs/leaderboard.json) includes synthetic inputs, minimized examples, reduced input constraints, digests, coverage and simulated line locations. [HISTOR](https://histor.modelmarket.dev/datasets/) observations by alexar76, compilation CC BY 4.0. Per-tool definitions belong to their authors. Derived and shortened for this report.

### MongoDB

The definition array now requires exactly one element. Empty and two-item arrays validate only against 3.5.0. A separate insert-many sample also fails.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · explain, export.

- `create-index` · `$.definition` · `$.properties.definition.minItems` · old accepted, new rejected · `{"collection": "events", "connectionId": "demo", "database": "demo", "definition": []}`
- `create-index` · `$.definition` · `$.properties.definition.maxItems` · old accepted, new rejected · `{"collection": "events", "connectionId": "demo", "database": "demo", "definition": [{"keys": {}, "type": "classic"}, {"keys": {}, "type": "classic"}]}`
- `insert-many` · `$.documents` · `$.properties.documents.minItems` · old accepted, new rejected · `{"collection": "events", "connectionId": "demo", "database": "demo", "documents": []}`

### Vercel Next.js DevTools

The port and toolName fields are now required by the schema. Older descriptions already called them required. The args field changed from string to object.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.

- `nextjs_call` · `$.args` · `$.properties.args.type` · old accepted, new rejected · `{"toolName": "get_errors", "args": "{}", "port": "3000"}`
- `nextjs_call` · `$.port` · `$.required` · old accepted, new rejected · `{}`
- `nextjs_call` · `$.toolName` · `$.required` · old accepted, new rejected · `{}`

### Chrome DevTools

The selector property disappeared from a closed object. A saved call with a page ID and selector fails the newer declaration.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.

- `take_snapshot` · `$.selector` · `$.additionalProperties` · old accepted, new rejected · `{"pageId": 1, "selector": "main"}`

### Sentry

This successful isolated capture added seven tools. A later 4.9.0 startup exited. No deletion was inferred from it. Dynamic capabilities can differ with credentials.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · get_profile, render_issue_chart, render_sentry_chart, search_errors, search_logs, search_metrics, search_traces.


### Microsoft Azure DevOps

Many explicit additionalProperties restrictions were removed. A smaller payload does not certify the speed or correctness of the service. A separate 2.8.1 rename incident is linked below.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · pipelines_build, pipelines_definition, repo_pull_request_thread_write, wit_backlog, wit_work_item, wit_work_item_attachment_link, wit_work_item_comment_write, wit_work_item_write.


### Microsoft Playwright

Release 0.0.88 documents a 1,000 request limit per tab. Schema compatibility cannot verify returned history.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### Supabase

The tool set still has 37 names. Check prompt instructions for get_advisors and get_issues.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### Cloudflare Docs

The results item no longer requires id. Consumers reading that field should handle missing values. The input-token metric cannot see this.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### Notion

Two package versions returned the same tool set. This cannot establish runtime equivalence.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### AWS Labs OSCAL

The description changed. No hard input break was demonstrated.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### MCP Filesystem

The recorded launch passed a single sandbox folder. Compare only within the same access profile.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### MCP Memory

The updated description warns that an unknown entity fails the entire call. This is a text change, not proof of a runtime change.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### GitHub Actions tools

For a literal name check, the old deny string misses actions_run_trigger. This projection tests only required keys. GitHub resolves aliases in some configuration paths. No live bypass is claimed.

Coverage · Static evidence. Example reference · `.claude/settings.json:3`. Fields not covered by the generator · none listed.

- `actions_run_trigger` · `$.method` · `$.required` · old accepted, new rejected · `{"owner": "example", "repo": "demo", "workflow_id": "build.yml", "ref": "main"}`

### Stripe MCP

0.2.5 parses --tools and requires it. 0.3.4 prints a warning and directs the user to key permissions instead. Verify scope independently. A launcher flag is not a tools/list snapshot.

Coverage · Static evidence. Example reference · `.mcp.json:3`. Fields not covered by the generator · none listed.


### Linear MCP

First-party changelogs describe the move to /mcp. The fixture tests endpoint text only. No claims about current uptime.

Coverage · Static evidence. Example reference · `.vscode/mcp.json:3`. Fields not covered by the generator · none listed.


### PartsTable

The measured date changed from 2026-12-19 to 2026-12-20. This changes serialized text. No provider cache was measured.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.


### Benefits City

offer_expired is no longer accepted. A counterexample is not evidence of a failed business transaction.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.

- `report_outcome` · `$.outcome_type` · `$.properties.outcome_type.enum` · old accepted, new rejected · `{"offer_id": "demo", "outcome_type": "offer_expired"}`

### Shugra

The observed gameId options changed. The server version remained 0.1.0.

Coverage · Digest-verified history. Example reference · `.github/agents/triage.md:3`. Fields not covered by the generator · none listed.

- `create_challenge_link` · `$.gameId` · `$.properties.gameId.enum` · old accepted, new rejected · `{"gameId": "crate-smasher", "targetScore": 1}`
