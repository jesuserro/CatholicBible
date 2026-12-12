# Contributing

Use a feature branch in an isolated worktree. Consult the [roadmap](docs/roadmap.md)
for scope and the [rights policy](docs/rights.md) before adding any content.

Use Python 3.13.18, uv 0.13.13, Taplo 0.10.0, Actionlint 1.7.12,
Gitleaks 8.30.1, and OSV Scanner 2.7.1. Use matching host tools or place
checksum-verified binaries in `.tools/bin/`.
The [CI workflow](.github/workflows/check.yml) records the verified Linux x64
assets and digests. Run `make check` locally. It checks authored TOML syntax
and formatting with Taplo, validates the workflow with Actionlint, synchronizes
the locked dev environment, checks Ruff formatting and lint, runs ty and strict Pyright,
runs unit tests and the isolated PostgreSQL integration checks, then scans Git history and the actual uv lockfile. Tests cover
legacy preservation, audit rules, and reproducible catalogue exports and rights checks. OSV
requires advisory service access. Findings and scanner errors fail the check.
Use `uv lock` to regenerate `uv.lock` after intentional version or dependency changes.

After committing, run `devxkit ci plan --expected-head SHA` and
`devxkit ci run --expected-head SHA` in the clean worktree, replacing `SHA`
with the full commit hash. Hosted checks execute the same Make target.

Run `make unit` for fast feedback and `make db-check` for the focused
database check after syncing dependencies. The integration check requires
Docker Compose and BuildKit with access to the pinned images and JDBC jar.
It fails if Docker, migration, or restore is unavailable. It never uses the
canonical Compose file. See [PostgreSQL operations](docs/postgresql.md).
