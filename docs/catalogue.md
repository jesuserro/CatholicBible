# Canonical book catalogue

The candidate contains 73 book identities, with 46 Old Testament and 27 New
Testament rows. Each row has a one-based project position, a stable
language-neutral ID, a testament code, and English and Spanish short names.

## Membership and order

Membership and names were checked against both official versions of paragraph
120. Sacra73 uses short display names, including Wisdom and Revelation in
English, and follows standard spelling where source variants differ (such as
Zechariah and Nahúm). Jeremiah and Lamentations have separate identities.
[Catechism §120 in English](https://www.vatican.va/content/catechism/en/part_one/section_one/chapter_two/article_3/iv_the_canon_of_scripture.html)
· [Catechism §120 in Spanish](https://press.vatican.va/archive/catechism_sp/p1s1c2a3_sp.html)

The project order starts with the Pentateuch, then historical books through
Esther, wisdom books, prophets, and the two Maccabees books. The New Testament
follows the conventional sequence from Matthew to Revelation. The position
is a display order and the three-character ID is the persistent identifier.
Sacra73 uses `BAR` inclusive of the Letter of Jeremiah and chooses `ESG` and
`DAG` as its IDs for Esther and Daniel including the additions. The catalogue
makes no statement about a specific Greek text or versification. It counts
none of the additions as separate books.
[USFM 3.2 Book Identifiers](https://docs.usfm.bible/usfm/3.2/doc/books.html)

## Provenance and rights decision

| Source | Verification scope | Local rights decision |
| --- | --- | --- |
| Vatican, Catechism §120 (English) | Canon membership and English book-name equivalents | Verification only. No source prose or third-party redistribution rights asserted. |
| Holy See Press Office, Catechism §120 (Spanish) | Canon membership and Spanish book-name equivalents | Verification only. No source prose or third-party redistribution rights asserted. |
| USFM 3.2 Book Identifiers | Identifier spellings and the convention for Baruch and integrated Esther and Daniel | Verification only. No source descriptions or table reproduced. |
| Sacra73 authored metadata, dataset 0.1.0 | Names, IDs, testament and project order | Authorized for local CSV and JSON candidate generation. CC0-1.0 proposed for these basic facts, pending Director acceptance and separate publication approval. |

The assignment supplies local generation authority. The
[candidate registry](catalogue-sources.toml) records the source revision,
verification URLs and roles, SHA-256 of the project-authored input, and the
local-only allowlist. The verification sources are documentation references.
The exporter reads the fixed project TSV, the registry, software version, and
the local CC0 terms. The [historical source inventory](sources.toml) and the
[public rights gate](rights.md) continue to govern legacy and release material.

## Local build

Run `uv sync --locked` and `make catalogue`. The output is ignored by Git
under `dist/catalogue/`. It contains `books.csv`, `books.json`,
`manifest.json`, `NOTICE.txt`, `CC0-1.0.txt`, and `SHA256SUMS`. Both data
files follow project position, use UTF-8 and LF, and carry the same fields.
JSON keys and checksum filenames are sorted. The manifest records software,
dataset and schema versions, coverage, provenance and proposed terms.
Input bytes are pinned separately from the output checksums and the build
uses no clock or network. Verify from the output directory with
`sha256sum -c SHA256SUMS`.
