# Rights and provenance

| Material created by this project | Terms | Authoritative text |
| --- | --- | --- |
| New code, schema, and migrations | Apache-2.0 | [Local text](../LICENSES/Apache-2.0.txt) · [Apache Software Foundation](https://www.apache.org/licenses/LICENSE-2.0.txt) |
| Project-owned creative datasets and annotations | CC-BY-4.0 | [Local text](../LICENSES/CC-BY-4.0.txt) · [Creative Commons](https://creativecommons.org/licenses/by/4.0/legalcode.txt) |
| Project-owned basic metadata, where rights permit | CC0-1.0 | [Local text](../LICENSES/CC0-1.0.txt) · [Creative Commons](https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt) |

Retain third-party terms and notices. Preserve the [historical MIT file](../LICENSE)
and inherited content. The historical notice does not establish redistribution
rights for Scripture translations or indexes. Keep private copyrighted material
and secrets outside Git.

## Source review and quarantine

The [source inventory](sources.toml) records candidate and historical sources.
Quarantine is a publication restriction. The historical files stay at their
original Git paths. The previous README attributed the section divisions to
the Navarra Bible. The legacy John extracts still need exact edition and
rights identification.

1. Identify the exact material, edition or dataset revision, publisher,
   provenance, and stable locator. Record the acquisition date and a checksum
   where available.
2. Locate primary license terms or written permission covering that revision.
   Record the evidence, rights holder, redistribution and derivative scope,
   format or territory limits, attribution, and applicable notices. Record
   reviewer, decision date, status, and approval scope. Keep any confidential
   evidence outside Git and record only a non-sensitive reference.
3. Review the edition's canon and versification, and verify any mappings.
   Submit the rights evidence and intended export scope for maintainer approval.
   Re-review on source, terms, or export-scope changes.

Every public artifact must be explicitly permitted for its source revision,
intended format, and use, with the required attribution and notices. Deny
export when provenance, permission, scope, or approval is missing, unknown,
expired, ambiguous, or conflicting. Apply the same rule to every input in
combined or derived material. The Navarra index and unidentified Bible
extracts are quarantined from new release artifacts until cleared.

On 2026-12-09, the Sacra73 Director approved CC0-1.0 and public CSV and JSON
distribution for the pinned revision of Sacra73-authored basic factual book
metadata. The [catalogue registry](catalogue-sources.toml) records that
decision and its scope. The EUNSA rights request is pending a response.
Approval of a code revision and clearance of its underlying content are
separate decisions.

## Content identity and editorial review

Use stable, language-independent canonical book identifiers and explicit
versification identifiers. Record source-native book, chapter, verse, and
segment or range coordinates alongside mappings to canonical passages.
Preserve verse splits, joins, omissions, and uncertain mappings explicitly.
A passage locator carries no implication that its wording is identical across
editions.

Store source text and its provenance separately from editorial structure,
relationships, and interpretation. Editorial assertions carry source or
evidence locators and their own review status. Use pending, accepted, or
rejected review decisions and preserve attribution, reviewer, and revision.
Editorial acceptance and permission to publish are independent decisions.

## WEBC candidate

The [WEBC source review](webc.md) records the exact source pin and the
publisher’s Public Domain dedication for the Bible text. The pending
publication scope covers numbered verse wording and native locators.
The original terms and auxiliary material remain in the private snapshot.
The Director reviews the exact Scripture revision and project-authored
mapping and coverage metadata for every proposed format. The existing
catalogue approval remains limited to its pinned CSV and JSON. Database
ingestion authorization is independent of distribution clearance.
