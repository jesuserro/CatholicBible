# Contributing

Use a feature branch in an isolated worktree. Consult the [roadmap](docs/roadmap.md)
for scope and the [rights policy](docs/rights.md) before adding any content.

GitHub Actions supplies the required validation for ordinary PRs. Run focused
local checks proportional to the change and complete any applicable local-only
obligations. Review the cumulative diff and report the exact candidate SHA,
commands, results, and anything unverified. Run the full local suite by
choice, when explicitly requested, or when a local obligation requires it.

Use Python 3.13.18, uv 0.13.13, Taplo 0.10.0, Actionlint 1.7.12,
Gitleaks 8.30.1, and OSV Scanner 2.7.1. Use matching host tools or place
checksum-verified binaries in `.tools/bin/`. The [CI workflow](.github/workflows/check.yml)
records the verified Linux x64 assets and digests. Use `uv lock` to regenerate
`uv.lock` after intentional version or dependency changes.

After `uv sync --locked`, use `make unit` for fast feedback and `make db-check`
for isolated PostgreSQL integration. The database check requires Docker
Compose and BuildKit with access to the pinned images and JDBC jar. It fails
if Docker, migration, or restore is unavailable and uses the disposable
Compose project described in [PostgreSQL operations](docs/postgresql.md).

`make check` runs the full suite. It checks authored TOML syntax and formatting,
validates the workflow, syncs the locked environment, checks Ruff formatting
and lint, runs ty, strict Pyright and unit tests, scans Git history and the
actual uv lockfile, and runs isolated PostgreSQL integration. The unit suite
covers legacy preservation, audit rules, rights, and reproducible catalogue
exports. OSV requires advisory service access. Findings and scanner errors
fail the check.

For an opted-in full local run with native evidence, use a clean committed
worktree. Preview with `devxkit ci plan --expected-head SHA` and execute with
`devxkit ci run --expected-head SHA`, using the full candidate SHA. Check shared
machine capacity before starting a full run. Use the default evidence location
for Capacity and inspect the receipt with `devxkit ci status`.

The required `check` job tests the exact PR merge tree. Use the Check workflow's
manual dispatch for a full hosted recheck and verify the selected revision.
See [CI and the main sentinel](docs/ci.md) for merge and rollout evidence.
