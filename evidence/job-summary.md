### MCP Upgrade Gate

<pre>MCP Upgrade Gate  /  offline  /  no telemetry
22 files · 13 references · 3 compared pairs
clock  1 → 2 tools   23 → 559 tokens   772daebb8d → ed18c6228a
github  1 → 1 tools   18 → 18 tokens   35682b89e8 → 167627570b
mongodb  1 → 1 tools   666 → 676 tokens   19f085765a → 3fa14882f8
WARN SILENT_DRIFT  .mcp-upgrade/current/clock.json:1  clock/  same serverInfo.version, different tool definitions  [5ca0686ea8f6bb1a5b5b]
WARN CONTEXT_BLOAT  .mcp-upgrade/current/clock.json:1  clock/  tool list grew  [462dc6a4f95f63f57db1]
WARN CACHE_BUST  AGENTS.md:1  clock/now  date-only change, possible cache invalidation  [9e23b710fe9a2e8cac80]
  also CLAUDE.md:1
WARN DEFINITION_CHANGED  AGENTS.md:1  clock/now  description changed  [403a66feb2dafacd74d3]
  also CLAUDE.md:1
WARN REVIEW_ALIAS  .agents/skills/example/SKILL.md:2  github/run_workflow  name absent in complete candidate declaration  [9afb8f7566800b8fd067]
  $.name  old ✓  new ✗  {&quot;name&quot;: &quot;run_workflow&quot;}
  membership, not execution
  also .claude/settings.json:4
  also claude_desktop_config.json:1
WARN UNSUPPORTED  .agents/skills/example/SKILL.md:2  github/run_workflow  CAN&#x27;T TELL: review alternative name resolution in this client  [6e1d1426c6c1a66cb327]
  successor: actions_run_trigger
  https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go
BLOCK PERMISSION_BYPASS  .claude/settings.json:4  github/run_workflow  literal restriction misses successor. Runtime access untested  [1fc0eb12240fee481a27]
  successor: actions_run_trigger
  https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go
WARN UNSUPPORTED  claude_desktop_config.json:1  github/run_workflow  CAN&#x27;T TELL: review alternative name resolution in this client  [252cfbe92994af1063d2]
  successor: actions_run_trigger
  https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go
BLOCK BREAKING_CONTRACT  .claude/skills/release/SKILL.md:2  mongodb/create-index  an old input fails the new schema  [a478ba09b5e6e0a12b93]
  $.definition  old ✓  new ✗  {&quot;collection&quot;: &quot;&quot;, &quot;connectionId&quot;: &quot;&quot;, &quot;database&quot;: &quot;&quot;, &quot;definition&quot;: []}
  rule $.properties.definition.minItems
  saved call examples.jsonl:1
  also .cursor/skills/triage/SKILL.md:2
  also .github/agents/triage.md:3
  also .cursor/skills/triage/SKILL.md:4
  also .github/copilot-instructions.md:1
BLOCK BREAKING_CONTRACT  .claude/skills/release/SKILL.md:2  mongodb/create-index  an old input fails the new schema  [15e90cc1e9cf12eed4a3]
  $.definition  old ✓  new ✗  {&quot;collection&quot;: &quot;&quot;, &quot;connectionId&quot;: &quot;&quot;, &quot;database&quot;: &quot;&quot;, &quot;definition&quot;: [{&quot;keys&quot;: {}, &quot;type&quot;: &quot;classic&quot;}, {&quot;keys&quot;: {}, &quot;type&quot;: &quot;classic&quot;}]}
  rule $.properties.definition.maxItems
  also .cursor/skills/triage/SKILL.md:2
  also .github/agents/triage.md:3
  also .cursor/skills/triage/SKILL.md:4
  also .github/copilot-instructions.md:1
3 blocking · 7 warnings. Not a security guarantee.</pre>
