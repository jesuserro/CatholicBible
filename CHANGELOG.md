# Changelog

## v0.4.0 candidate

- Added native passage spans, private WEBC outline recovery and immutable
  accepted outline revisions. See the [candidate notes](releases/v0.4.0.md).

## v0.3.0 candidate

- Added pinned WEBC ingestion for the complete Catholic book set and the
  revision-scoped native unit schema.
- Added private, rights-gated distribution candidates with cross-format
  validation and PostgreSQL restores.

See the [v0.3.0 candidate notes](releases/v0.3.0.md) for source and scope.

## v0.2.1 candidate

- Use focused local validation and require the full hosted PR check on the
  exact merge tree.
- Validate every main push and reuse isolated PostgreSQL integration only
  with verified GitHub Actions evidence. Add manual full hosted dispatch.

See the [v0.2.1 candidate notes](releases/v0.2.1.md) for rollout acceptance.

## v0.2.0

- Added pinned PostgreSQL 19 and Liquibase infrastructure with isolated database checks.
- Added schema revision 1 for the bilingual canon, source rights, editions, and passage mappings.
- Added a transaction-safe loader for the released catalogue and a private backup and restore drill.

See the [v0.2.0 release notes](releases/v0.2.0.md) for scope and activation.

## v0.1.1

- Added a deterministic audit and correction ledger for the ten inherited Markdown files.
- Added a bilingual book catalogue with Sacra73 canonical IDs, including `EST` and `DAN` for books with Catholic additions, and a rights-gated CSV and JSON build.
- Recorded the Director’s 2026-12-09 CC0-1.0 approval for public CSV and JSON distribution of the authored basic metadata.
- Added audit, archive, and export integrity checks to the shared validation gate.

See the [v0.1.1 release notes](releases/v0.1.1.md) for scope and rights status.

## v0.1.0

- Established project governance, architecture decisions, and the roadmap.
- Documented the legacy inventory, source rights review, and publication rules.
- Added locked tooling and a shared local and CI validation gate.
- Excluded the historical English and Spanish Markdown from source archives.

See the [v0.1.0 release notes](releases/v0.1.0.md) for scope and archive details.
