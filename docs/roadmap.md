# Roadmap

Each version needs Director review of its acceptance evidence before the next
dependent wave starts. A reviewed code revision and clearance for publishing
its artifacts are separate gates.

| Version | Scope and acceptance |
| --- | --- |
| v0.1 | Project foundations and governance. Preserve legacy bytes, document rights and architecture, and validate the exact commit. |
| v0.1.1 | Legacy Markdown Recovery & Data Quality. Establish a reproducible audit, review anomalies, and prepare a bilingual catalogue containing only approved project-authored basic metadata. |
| v0.2 | PostgreSQL foundations. Verify PostgreSQL 19 and Liquibase, establish reproducible migrations, and test with Python, Psycopg, and pytest. |
| v0.3 | Text. Ingest a cleared edition with reproducible checks and verified passage mappings. Publish early complete text distributions once canon coverage and redistribution rights are verified. |
| v0.4 | Index. Establish reviewed editorial structure and passage links with traceable provenance. |
| v0.5 | References. Ingest cleared references and validate source and target locators. |
| v0.6 | Releases. Automate reproducible cumulative data projections with rights checks, notices, and manifests. |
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

## v0.1.1 acceptance and rights gate

Preserve the historical Markdown byte-for-byte. Produce a reproducible
inventory and classify anomalies with path and line evidence. The 373
double-prefix matches and six nonconsecutive numeral matches are heuristic
observations. Confirm each proposed correction against evidence before
applying it to a derived representation. Keep unresolved cases visible.
Validate the catalogue against all 73 canonical books and verify stable,
unique identifiers, metadata provenance, and clearance before public export.
The Director approved the [legacy audit](legacy.md) and cleared the pinned
[bilingual catalogue](catalogue.md) metadata for CC0-1.0 and public CSV and JSON
distribution on 2026-12-09. The delivery files are staged for release review.
Exclude Navarra-derived text, unidentified John extracts, and legacy
copyrighted editorial content from packages and releases.

## Data and technical releases

Data releases are cumulative snapshots of cleared material, starting with the
book catalogue and adding complete text distributions in v0.3 once cleared.
Keep distinct versions for technical and data releases. Each technical
release manifest links to compatible data release manifests with artifact
versions and checksums. Data manifests record coverage, source revisions,
attributions, and rights. GitHub Releases is the primary distribution channel.
GHCR is optional for container artifacts.

## v0.2 prerequisites

Start from the reviewed v0.1.1 revision. Place Python implementation under
`src/` from v0.2, or establish that layout in v0.1.1 if normalization code
is needed then. The operator reported cached
`postgres:19.0-trixie` and Liquibase 5.0.4. Verify current stable upstream tags,
platform support, and image digests before using them. Pin base images by
digest and use BuildKit or Bake for reproducible builds when there is a
service image to build. Keep dependencies locked and run service processes
as non-root. Use wheels from `uv build` or a wheelhouse when the packaging
or deployment model justifies them.

Start with one canonical PostgreSQL 19 Docker instance backed by persistent
storage and backed up to a private NAS. CI uses a distinct disposable
database with no access to the canonical instance or its volumes. Neon is
an optional later deployment choice.
