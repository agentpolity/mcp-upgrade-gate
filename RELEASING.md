# Publishing agentpolity/mcp-upgrade-gate

[Repository](https://github.com/agentpolity/mcp-upgrade-gate) · [Leaderboard](https://agentpolity.github.io/mcp-upgrade-gate/) · [Actions](https://github.com/agentpolity/mcp-upgrade-gate/actions) · [Data corrections](https://github.com/agentpolity/mcp-upgrade-gate/issues/new?template=data-correction.yml)

## First publication

1. Create the [agentpolity organization](https://github.com/organizations/plan). Use an active organization account with repository creation and administration rights, GitHub CLI access to membership, workflow updates, Actions and Pages, Git, Python 3.11+ and uv. Review all files intended for public release. Protect main and release tags, review DCO sign-offs and limit deployment permissions.
2. From the clean, signed-off main checkout, run the [local checks](CONTRIBUTING.md), then `bash scripts/publish_to_agentpolity.sh`. Use `--check` for preflight only or `--main-only` to omit tagging. The script creates or resumes the named public repository, verifies Issues, private vulnerability reporting, the pypi environment and Pages Actions, then pushes main without force. It checks the exact main SHA, CI matrix, Action smoke job and deployed HTML. It prints links to GitHub runs and jobs. Rerun after resolving any configuration or workflow error. Existing environment rules and divergent refs are preserved.
3. Before confirming release, [configure the PyPI Pending Publisher](https://pypi.org/manage/account/publishing/). Select GitHub with project **mcp-upgrade-gate**, owner **agentpolity**, repository **mcp-upgrade-gate**, workflow **release.yml**, environment **pypi**. Review the [GitHub environment](https://github.com/agentpolity/mcp-upgrade-gate/settings/environments), restrict the pypi environment to approved tags and add an independent reviewer where available. Never enter API keys into this script. GitHub cannot confirm your PyPI account settings.
4. Only after checking those settings, type `PUBLISH v0.1.0` at the script's terminal prompt. Enter skips. A noninteractive run never pushes tags. The script pushes `v0.1.0`, waits for the release workflow and checks the published PyPI wheel against the local code and entry point before creating `v0`. A failed release must be investigated on GitHub before retrying. If PyPI indexing lags, rerun from the same commit. The script never overwrites a tag or releases a new version automatically.
5. Verify [PyPI distribution files](https://pypi.org/project/mcp-upgrade-gate/0.1.0/#files), provenance, clean installation and the official Action. Then run the one-line switch below. Review and sign off the README and HTML diff and push it to main. Public quickstarts change only after that push. Keep the previously released wheel intact.

```sh
python3 scripts/switch_to_public_release.py
```

The switch checks the current PyPI project, version, repository, non-yanked wheel and SHA-256, then compares bundled code, assets and CLI entry points. It does not execute downloaded code. A failed verification leaves both quickstarts unchanged.

The optional [organization profile](ORG_PROFILE_README.md) belongs at `profile/README.md` in `agentpolity/.github`. The bootstrap script never writes to another repository.

[Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) · [Attestations](https://docs.pypi.org/attestations/producing-attestations/) · [GitHub Pages deployments](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
