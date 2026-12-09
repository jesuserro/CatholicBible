# Roadmap

Each version needs Director review of its acceptance evidence before the next
dependent wave starts. A reviewed code revision and clearance for publishing
its artifacts are separate gates.

| Version | Scope and acceptance |
| --- | --- |
| v0.1 | Project foundations and governance. Preserve legacy bytes, document rights and architecture, and validate the exact commit. |
| v0.2 | PostgreSQL foundations. Verify PostgreSQL 19 and Liquibase, establish reproducible migrations, and test with Python, Psycopg, and pytest. |
| v0.3 | Text. Ingest a cleared edition with reproducible checks and verified passage mappings. |
| v0.4 | Index. Establish reviewed editorial structure and passage links with traceable provenance. |
| v0.5 | References. Ingest cleared references and validate source and target locators. |
| v0.6 | Releases. Build reproducible versioned projections with rights checks, notices, and manifests. |
| v0.7 | Entities. Introduce sourced people, places, and related entity links. |
| v0.8 | Themes and evidence. Record reviewed thematic assertions with passage-level evidence. |
| v0.9 | Metrics. Publish reproducible definitions, coverage, and calculations. |
| v0.10 | Similarity. Version and evaluate similarity methods and results. |
| v0.11 | Study Astro. Build an Astro and TypeScript study interface against reviewed projections. |
| v0.12 | Visual Explorer. Expose traceable relationships in explorable views. |
| v0.13 | Connected experience. Link study and exploration with shared passage identity. |
| v1.0 | Stable release. Document compatibility and verify data integrity, usability, and reproducible delivery. |

Later work includes red-letter presentation, additional languages, tradition
sources, and an API or MCP interface.

## v0.2 prerequisites

Start from the reviewed v0.1 commit. The operator reported cached
`postgres:19.0-trixie` and Liquibase 5.0.4. Verify current stable upstream tags,
platform support, and image digests before using them. Pin base images by
digest and use BuildKit or Bake for reproducible builds when there is a
service image to build. Keep dependencies locked and run service processes
as non-root. Use wheels from `uv build` or a wheelhouse when the packaging
or deployment model justifies them. Use only disposable, project-scoped
resources for development and tests.
