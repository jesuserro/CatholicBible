# Sacra73

**Sacred Scripture. Living Tradition.**

Sacra73 (S73), formerly CatholicBible, is an independent open Catholic
Scripture knowledge platform in development, with no official Church
affiliation. Its scope is the 73 books of the Catholic canon. It will
represent existing Scripture editions and structured relationships in
PostgreSQL 19 and publish reviewed releases for static delivery. The project
does not produce a new Bible translation.

Planned open projections include PostgreSQL databases, SQL, Markdown, plain
text, CSV, JSON, and Obsidian vaults. Each projection will carry its source,
version, and rights information. See the [roadmap](docs/roadmap.md).

## Current status

[v0.1.1](https://github.com/jesuserro/sacra73/releases/tag/v0.1.1) published the
English and Spanish [book catalogue](docs/catalogue.md) under CC0-1.0.
Run `uv sync --locked` and use `make audit` for JSON audit findings or
`make catalogue` to build the catalogue locally under `dist/catalogue/`.

The [v0.2.0 release](releases/v0.2.0.md) adds PostgreSQL migrations,
an isolated database test and an approved catalogue loader. The
[operations guide](docs/postgresql.md) covers Director activation and
private backups. The [v0.2.1 candidate](releases/v0.2.1.md) updates CI policy.
The [v0.3.0 candidate](releases/v0.3.0.md) adds private WEBC ingestion and
review projections for the 73-book Catholic edition.
Text ingestion and study interfaces are future work.

- English paths: [general index](en/index.md), [book list](en/books.md),
  [Genesis](en/Gn/index.md), [John](en/Jn/Jn-index.md)
- Spanish paths: [general index](es/index.md), [book list](es/books.md),
  [Genesis](es/Gn/Gn-index.md), [John](es/Jn/Jn-index.md)

Source archives omit the historical `en/` and `es/` trees. These links require
the repository, where the files remain tracked and accessible in Git history.

The [legacy inventory](docs/legacy.md) explains the contents and their limits.
The [rights policy](docs/rights.md) defines the terms for new work and the
clearance required before inherited content can enter a release. The
[historical MIT notice](LICENSE) is preserved.

See [Contributing](CONTRIBUTING.md) to work on the project.
