# Show HN: Diff MCP server upgrades against your Git repo files, offline

**Submission URL**

https://agentpolity.github.io/mcp-upgrade-gate/

## First comment draft

When an MCP server changes a tool, I still have to find the line in our repo that depends on it. That might be a saved call in a test fixture or a deny rule in `.claude/settings.json`. MCP Upgrade Gate puts the line next to the change and, when it finds one, an input that used to validate.

I checked the digests of 12 selected pairs of `tools/list` snapshots against HISTOR. In three pairs I found inputs that passed the old schema and failed the new one.

MongoDB 3.5.0 → 3.6.0 kept 27 tools. An empty `definition` array used to validate for `create-index`. The new schema requires exactly one entry. Chrome DevTools 1.16.0 → 1.17.0 dropped `selector` from `take_snapshot`, so `{"pageId":1,"selector":"main"}` fails validation. Sentry 4.8.0 → 4.9.0 added seven tools. The serialized tool list grew from 33,213 to 39,329 tokens (+6,116 tokens with `o200k_base`).

Separately, GitHub renamed `run_workflow` to `actions_run_trigger`. A deny list that compares names literally and contains only `mcp__github__run_workflow` misses the new name. Some clients resolve aliases, so the gate flags a gap only when you explicitly configure literal matching.

```sh
uvx mcp-upgrade-gate demo
```

The demo uses a simulated repo and exits 1 on purpose.

Snyk Agent Scan checks for security risks, and mcpdiff compares server interfaces. HISTOR records what servers advertised over time, and the gate checks how a change affects files in your checkout.

It doesn't test runtime behavior or prompt injection. Without two comparable manifests, the check fails closed on removal claims and reports `INCOMPLETE` as a CI warning.

Where did the last MCP upgrade break something in your repo, and how did you track it down?

When a tool is renamed, what evidence would you want before allowing CI to block the merge over a stale deny rule?

---

**Maintainer note** — Use your own words when posting under the [HN guidelines](https://news.ycombinator.com/newsguidelines.html) and [Show HN guidelines](https://news.ycombinator.com/showhn.html). Check the [measurements and source links](https://github.com/agentpolity/mcp-upgrade-gate/blob/main/evidence/RESULTS.md) and [GitHub alias map](https://github.com/github/github-mcp-server/blob/63c7db030a081b0ff1a4de7ab10f237da4fac491/pkg/github/deprecated_tool_aliases.go).
