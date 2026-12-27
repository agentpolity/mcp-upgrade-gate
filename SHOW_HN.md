# Show HN launch copy

Editorial draft for the maintainer. [HN's community rules](https://news.ycombinator.com/newsguidelines.html) require a human-authored submission. Use the actual release and your own words. Do not automate posting.

## Title

Show HN: MCP Upgrade Gate – Find broken tool references in your Git repo, offline

## Link

[MCP Upgrade Gate explorer](https://agentpolity.github.io/mcp-upgrade-gate/) · [Source at agentpolity/mcp-upgrade-gate](https://github.com/agentpolity/mcp-upgrade-gate)

Before submitting, verify the public explorer, source and release in a clean browser.

## Launch story

I wanted to answer a question that a server-side diff leaves open. Which line in my own repository should I change before upgrading an MCP server?

I compared 12 historical MCP tool-list pairs. Three had inputs that validated against the old declaration and failed the newer one. One example is MongoDB’s create-index. The tool count stayed at 27, but the definition array went from accepting zero or multiple entries to requiring exactly one. Chrome DevTools dropped a selector field from take_snapshot. There are seven failing paths in the selected pairs. These are schema counterexamples, not seven production incidents.

The trickier case was a renamed GitHub Actions tool. A literal deny list can miss a renamed tool, but some clients resolve aliases. The checker shows the rule, the name mapping and the repository line. It refuses to claim a permission gap when it cannot establish how that rule is matched.

The command scans tracked client settings, Skills, custom agents, instructions and package declarations. It runs without a model, a token or telemetry. You can start with no configuration. For an actual upgrade decision, give it two complete manifests for the same scope. It can also check saved examples locally. A partial capture cannot establish removal.

The explorer includes controls and the two token totals that differed when I reconstructed JSON from the archive. You can try the examples in a browser without installing anything.

I’d particularly like to hear about two cases. Which tool reference did a real upgrade break for you? Which warning would you immediately turn off in CI?

## Before posting

Read [Show HN](https://news.ycombinator.com/showhn.html), test the published link in a clean browser, make sure the source is downloadable, and verify the install command outside the development checkout. Keep replies focused on individual receipts and corrections.
