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

## WEBC scoped approval

On 2026-12-12 the Sacra73 Director approved the exact `eng-web-c` revision
and digest recorded in the [source registry](sources.toml). The approval
covers numbered verse wording, the 138 Psalm descriptive and acrostic titles,
the Sirach 51 prayer heading, and their native locators for Markdown, TXT, CSV,
JSON, JSONL, SQL and PostgreSQL custom dump, including gzip and ZIP
packaging. The publisher’s Public Domain dedication and trademark
condition apply to the verse wording. The project’s CC0-1.0 dedication
applies separately to factual book mappings and coverage and artifact
metadata for the same scope. The [WEBC source review](webc.md) records
all other retained private material and the evidence for the 139 included structural units. The
default for other revisions, material and formats remains deny.

## WEBC native outline JSON approval

The Sacra73 Director approved the exact native outline snapshot pinned in the
[source registry](sources.toml) for JSON distribution. CC0-1.0 applies to
Sacra73 factual marker codes and positions, section identities and hierarchy,
and native passage locators and their relationships. CC-BY-4.0 applies to
original Sacra73 ranges explicitly labeled `sacra73-inference`.

The export excludes all source wording, notes, front matter, archived material
and Navarra content. It retains eBible.org attribution and terms and links
to the existing WEBC wording distribution. The approval authorizes this
field scope and format. The Director controls publication separately.
