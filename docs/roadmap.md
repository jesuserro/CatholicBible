# Roadmap

Each version needs Director review of its acceptance evidence before the next
dependent wave starts. A reviewed code revision and clearance for publishing
its artifacts are separate gates.

| Version | Scope and acceptance |
| --- | --- |
| v0.1 | Project foundations and governance. Preserve legacy bytes, document rights and architecture, and validate the exact commit. |
| v0.1.1 | Published. Legacy Markdown Recovery & Data Quality established a reproducible audit and released the approved project-authored bilingual catalogue. |
| v0.2 | PostgreSQL foundations. Verify PostgreSQL 19 and Liquibase, establish reproducible migrations, and test with Python, Psycopg, and pytest. |
| v0.2.1 | GitHub-first validation and lightweight main sentinel. Verify full rollout CI and measure eligible reuse on the next substantive PR. |
| v0.3 | Text. Ingest a cleared edition with reproducible checks and verified passage mappings. Publish early complete text distributions once canon coverage and redistribution rights are verified. |
| v0.4.0 | Native Outlines & Versioning. Recover sparse edition-native structure with stable passage links, source evidence, rights and immutable reviewed revisions. |
| v0.4.1 | S73 Reference Outline. Develop a translation-independent editorial outline in Spanish, then English. Pilot Genesis, John, Psalms and Daniel in that order. Require independent review before expansion. |
| v0.4.2 | Alternative Outlines. Support reviewed literary, narrative and thematic structures with discontinuous or overlapping ranges. |
| v0.4.3 | Versioned Structural Fingerprints. Deterministically measure tree structure, depth, boundaries, density, coverage, branching, relative lengths and distributions. Version methods and results independently and reuse identical results. Prototype visualizations with real data. |
| v0.4.4 | Spanish Edition. Review Torres Amat as a candidate, including edition-specific rights and native coverage. |
| v0.4.5 | Latin Edition. Review the Clementine Vulgate as a candidate, including edition-specific rights and native coverage. |
| v0.4.6 | Multiedition Structural Consensus. Require verified mappings, distinguish missing data from measured zero, and account for source dependencies before counting independent evidence. |
| v0.5 | Connections. Ingest cleared references and validate source and target locators. |
| v0.6 | Open Data Packs & Observatory. Automate reproducible cleared releases with rights, notices, manifests and visible coverage. |
| v0.7 | Entities and chronology. Introduce sourced people, places, timelines and related links. |
| v0.8 | Themes and evidence. Record reviewed thematic assertions with passage-level evidence. |
| v0.9 | Metrics. Publish reproducible definitions, coverage, and calculations. |
| v0.10 | Multidimensional Fingerprints. Version and evaluate similarity methods and results. |
| v0.11 | Astro Study. Build an Astro and TypeScript study interface against reviewed projections. |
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
distribution on 2026-12-09. The [v0.1.1 release](https://github.com/jesuserro/sacra73/releases/tag/v0.1.1)
publishes catalogue dataset 0.1.0. The EUNSA rights request is pending.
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

## v0.2 foundation

The [PostgreSQL operations guide](postgresql.md) records the verified pins,
isolation, migration and restore commands. The [v0.2.0 technical
manifest](../releases/v0.2.0.json) references the published catalogue.
The Director activates the single canonical WSL Docker instance after review.
NAS copies are deferred pending recovery. CI uses its own disposable
Compose project and volume. Neon remains an optional later deployment choice.
