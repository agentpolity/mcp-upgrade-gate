# Security policy

Security fixes target the most recent release. Use [Security → Report a vulnerability in agentpolity/mcp-upgrade-gate](https://github.com/agentpolity/mcp-upgrade-gate/security/advisories/new) to send a private advisory. If the channel is unavailable, ask for a private contact in a public issue without disclosing details. Include the version, OS, minimal sanitized reproduction and impact. Do not post tokens, private manifests or original customer traces. Coordinate disclosure with maintainers.

The default scan reads files locally. Installation may require network access. The optional capture command is for trusted programs only. Its isolation is not a boundary for hostile code. Treat manifests and pull requests as untrusted inputs. Run on a disposable runner with read-only checkout permissions, no secrets and no privileged pull_request_target context. Pin the Action to a reviewed commit. Review policy and baseline changes separately.

The report may include file names, server and tool names and parts of schemas. Review summary visibility before enabling CI. A schema counterexample or unmatched literal rule does not demonstrate successful unauthorized access.
