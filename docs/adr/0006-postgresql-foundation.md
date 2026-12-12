# 0006. First PostgreSQL schema and catalogue load

Accepted and published in v0.2.0. Liquibase change `001-foundation`
establishes database schema revision 1. The foundation software release
is 0.2.0; the published catalogue data revision remains 0.1.0 (distributed
with v0.1.1). The CSV/JSON manifest has its own schema version. Later
software-only patches do not change these data or database schema versions.

- The `sacra73` namespace identifies books. Canon membership owns order
  and testament. Canon-specific names are keyed by book and language
  and inherit membership provenance. `BAR`, `EST`, and `DAN` include
  their Catholic additions as described in the [catalogue](../catalogue.md).
- Source revisions record checksums and provenance. Format-specific
  publication approvals are explicit. Missing approval denies publication.
  The ingestion role is trusted to record the pinned catalogue approval.
  The foundation has no database-to-public-release pipeline. The catalogue
  exporter continues to enforce its own revision and rights allowlist.
- Edition revisions reference a specific versification version. Chapters
  and verses are explicit coordinates within that version. Segment zero
  denotes a whole verse and positive integers order segments. Edition
  wording lives separately and preserves the native book, chapter, verse
  or range, and optional segment as opaque source identifiers.
- A passage groups ordered, inclusive spans in one versification version.
  Each span stays within one book and can cross chapters. Represent a
  cross-book passage with a separate span per book in the desired order.
  Foreign keys require real endpoints. Future edition loaders must verify
  the completeness of intermediate coordinates, contiguous span positions,
  non-overlapping spans where the edition requires them, and total canon
  coverage. Schema revision 1 allows a passage to be assembled incrementally.
- Mappings relate versioned passages, with a nullable target passage for
  an explicit omission in a known target versification. Split and join
  mappings use wider spans or multiple ordered spans on either side.
  Mappings carry their own source revision. Equality of locators carries
  no equivalence claim about wording.

The catalogue ingests only the approved v0.1.1 release inputs. All
edition, verse and mapping rows in validation are synthetic and disposable.
