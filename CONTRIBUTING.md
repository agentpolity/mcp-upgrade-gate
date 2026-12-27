# Contributing

Use Python 3.11–3.13 and uv. From a clean checkout run

```sh
uv sync --frozen
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest -q
uv run --frozen python scripts/recheck.py
```

For a dependency change, run `uv lock` and include the reviewed `uv.lock`. Keep the wheel version, Action pin and docs consistent. Use `uv build` and test the built wheel before proposing a release. See [release checks](RELEASING.md).

Each commit in a pull request needs a [Developer Certificate of Origin 1.1](https://developercertificate.org/) sign-off. Read the certificate and use `git commit -s` only if you can certify your contribution. The trailer is `Signed-off-by: Your Name <your-email>`. No CLA. Code is Apache-2.0. Contributions to the derived comparison data are CC BY 4.0. Keep third-party terms, attribution and change history intact.

Prefer a reproducible, sanitized fixture and a test. Include before/after declarations, coverage limits and the exact source for a rule. Never add credentials, private traces or an automatic server launch. Update the JSON and run `uv run --frozen python scripts/embed.py` to synchronize the explorer. Report public data errors via the [correction template](.github/ISSUE_TEMPLATE/data-correction.yml). Follow the [code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).

## Release-only checks

Run `uv run --frozen python scripts/check_wheel.py` to compare the distributed wheel with the source and notices. With Playwright and Chromium already installed, run `python scripts/browser_smoke.py` or supply a Chromium executable path as its only argument. The offline browser check refreshes the three screenshots under `evidence/`. Its clipboard test intercepts the copy payload without writing to your system clipboard.
