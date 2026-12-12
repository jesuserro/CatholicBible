# 0008. Native passages and outline revisions

Candidate for v0.4.0 Director review.

Keep the canonical passage, span and mapping schema available for verified
versifications. Those tables have no WEBC ingest records at revision 2.
Migration 003 adds edition-native passages alongside them. Each ordered span
references one whole numbered or structural unit through its exact edition
and source revision. Resolve the archive member through the native book and
use the unit's half-open source byte offsets. This preserves bridges, empty
wording, segment suffixes and unnumbered text. Multi-unit passages preserve
their specified order. A section can link to several passages, including
discontinuous selections. Finer Unicode offsets within wording can extend
this model once a reviewed use case defines their scheme and digest.

An outline identity has a kind. Accepted revisions carry a reason, content
digest, reviewer, review date and rights assessment. Section identifiers can
be reused across revisions, with titles keyed by language. Parent references
stay within the revision and must point to an earlier position, so depth
can vary and cycles cannot form. Position is a global display order within
each revision. Insert sections, multilingual titles and links before inserting
the accepted revision row in the same transaction. The database seals those
rows on acceptance and keeps linked passage spans append-only. A predecessor
must be the immediately preceding revision of the same outline. Records
awaiting review stay in private candidate files or in the dry-run transaction.
The schema grants access to the owner only.

Native recovery uses archive byte evidence. It reuses existing approved
structural units by locator. Source headings and inferred text links are
recorded independently. Stable section identifiers are established from the
first pinned archive; a later reviewed revision should carry forward identifiers
where editorial identity is established. No cross-edition mapping is created.
Fingerprint methods can consume the revision digest and ordered structure.
Their methods, calculations and result versions are deferred.
