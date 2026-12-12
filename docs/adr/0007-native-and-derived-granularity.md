# Preserve source granularity

Accepted by the Director for v0.3.0.

Preserve native granularity, enable finer derived granularity, and never lose
source fidelity.

An edition has an identity, title, language, edition version, source revision,
and versioned versification. Ingest the publisher’s original archive by digest.
Keep the content and structure recoverable from the member and half-open byte
offsets. Source order and the project canon order describe different sequences.

Each native unit has an opaque, edition-revision-scoped locator, verbatim
labels, an ordered position, Unicode wording, and an inclusive interval in
that edition’s coordinates. Both ends of the interval retain any native
segment suffix. A bridge carries its wording once. Preserve numbered empty
units and report missing labels. A cross-edition mapping requires separate
evidence. The WEBC mapping in this wave links only source books to Sacra73
book identities and native units to the source edition’s chapter and verse
coordinates.

A future derived span can reference a native unit and use half-open Unicode
code-point offsets into the immutable wording, with a specific text digest,
span scheme and version, and provenance. Multi-unit selections can order
several spans. Validate boundaries, version changes and the target digest.
Keep the derived identifiers independent of source labels such as `10a`.
This wave adds the native identity and immutable text that future spans
require.

The additive migration leaves the existing catalogue, legacy records and
passage-mapping tables available to their current callers. Because the existing
`verse_text` key targets a single coordinate, the loader uses the native tables
for all WEBC units, including bridges.
