# Legacy Markdown inventory

Baseline commit `64ff719f1c55946509ffba848a31f63514aea726` contains ten
Markdown files under `en/` and `es/`. The Git tree objects and working copy
bytes are verified by the repository tests.

| Paths | Contents |
| --- | --- |
| [es/index.md](../es/index.md), [en/index.md](../en/index.md) | Identical Spanish general index. 3,734 numbered entries at six tab-indentation levels, including 73 top-level books. The 126 explicit brace-delimited Scripture references all use the Genesis identifier `Gn`. |
| [es/books.md](../es/books.md), [en/books.md](../en/books.md) | Spanish list has 73 wiki-link lines. English list has 66. |
| [es/Gn/Gn-index.md](../es/Gn/Gn-index.md), [en/Gn/index.md](../en/Gn/index.md) | Separate Genesis index mappings in each language tree. |
| [es/Jn/Jn-index.md](../es/Jn/Jn-index.md), [en/Jn/Jn-index.md](../en/Jn/Jn-index.md) | Separate John index mappings in each language tree. |
| [es/Jn/Jn-1-1-18-prologo.md](../es/Jn/Jn-1-1-18-prologo.md), [en/Jn/Jn-1-1-18-prologue.md](../en/Jn/Jn-1-1-18-prologue.md) | Historical John prologue extracts pending source identification and clearance. |

Counts use numbered lines grouped by leading tab count, contents enclosed in
literal braces, and book-list lines beginning with `* [[`. These counts describe
the baseline. See the [rights policy](rights.md) for publication eligibility.

## v0.1.1 audit

Run `uv sync --locked` and `make audit > /tmp/sacra73-legacy-audit.json`
from a checkout. The command reads the ten UTF-8 Markdown files recorded in the [source inventory](sources.toml) and emits
JSON to stdout. Each file record contains its repository path, raw-byte SHA-256,
line count, counts by rule, and findings with one-based line numbers and fixed
reasons. A line can have multiple findings. The report carries no heading,
verse, locator string, or wiki-link label. The source archive deliberately lacks
the legacy trees, so running this audit requires a checkout.

| Path | Lines | Explicit references | Entries without explicit locators |
| --- | ---: | ---: | ---: |
| `en/Gn/index.md` | 137 | 126 | 1 |
| `en/Jn/Jn-1-1-18-prologue.md` | 62 | 1 | — |
| `en/Jn/Jn-index.md` | 83 | 69 | 14 |
| `en/books.md` | 88 | 0 | — |
| `en/index.md` | 3,734 | 126 | 3,608 |
| `es/Gn/Gn-index.md` | 137 | 126 | 1 |
| `es/Jn/Jn-1-1-18-prologo.md` | 62 | 1 | — |
| `es/Jn/Jn-index.md` | 83 | 69 | 14 |
| `es/books.md` | 98 | 0 | — |
| `es/index.md` | 3,734 | 126 | 3,608 |

### Rules and review

- **Inventory and language.** Count decoded lines using Python
  `str.splitlines()`, including blank lines. Group exact duplicates by SHA-256.
  The two general indexes have SHA-256
  `d430c60e09a7617f39cf5b785c4287e4908d96ec004f8a024d6bff159a9ae46d`.
  Manual reading confirmed the Spanish content under the English path. The
  tool records this known mismatch conditionally on the duplicate pair.
  It performs no automatic language detection.
- **Numbering and hierarchy.** An ordered marker is one to nine ASCII digits,
  a dot, whitespace, and content. Leading tabs count as levels. Spaces or a
  skipped parent depth are candidates. A marker at an existing depth expects
  the preceding sibling plus one; a new group expects one. A new parent drops
  deeper state and a Markdown heading resets the list. A digit prefix followed
  by a dot or closing parenthesis that fails the ordered pattern is a malformed
  or unsupported marker candidate. A matching decimal or Roman-letter prefix
  inside the item is editorial. The audit counts ATX headings separately by
  level and checks decimal heading siblings below the document title. Each
  prologue has 18 bare verse labels, which are counted separately.
- **Sequence observations.** Each identical general index has depths
  `73 / 454 / 1,359 / 1,674 / 171 / 3` from zero to five tabs. Each has 373
  double-prefix observations and six sequence candidates at lines 1565, 1579,
  1615, 1658, 2814 and 3160. These counts apply to each copy of one underlying
  index. The editorial prefixes and intended sibling numerals remain pending
  review. The audit found zero malformed-marker or indentation candidates.
- **References.** The scanner counts literal brace contents and parenthesized
  `Gn` or `Jn` followed by whitespace and a digit. Accepted locator shapes are
  a chapter, a chapter with a comma or colon and verse, or an inclusive range
  with a chapter, verse, or chapter-and-verse endpoint as appropriate. Verse
  tokens allow one lowercase segment letter. Dot-separated spans each need
  their own chapter. Positive coordinates and endpoint ordering receive
  mechanical checks. Numbering limits, verse existence, punctuation meaning,
  edition alignment, and source versification still require review.
  Missing locators are counted on general-index list items and Genesis/John
  mapping entries and headings. This includes structural headings for which a
  locator may be unnecessary. It cannot establish that an entry lacks an implied
  locator or that a parsed locator points to the right passage.
- **Reference findings.** Five locators use noncompact spacing, documented in
  the ledger below. Five occurrences use unsupported locator syntax. The
  chained range at line 14 in both general indexes and line 16 in both Genesis
  mappings is pending, as is the chained range at `en/Gn/index.md:85`.
  The parallel record at `es/Gn/Gn-index.md:85` and the general indexes at line 77
  use dot separation. That difference needs edition evidence to resolve.
  No nonpositive coordinates or descending ranges were found within the
  supported grammar. Unsupported syntax alone does not establish an invalid
  reference.
- **Wiki links and coverage.** Count each `[[…]]` occurrence and count list
  lines starting with `* [[` separately. Destination checks compare the complete
  link target with case-sensitive Markdown stems in the same language tree.
  Aliases, anchors, case-insensitive vault behavior and external notes are
  outside this check. All 141 target occurrences lack exact destinations.
  The Spanish list has 73 lines and 75 targets because lines 36 and 38 each
  contain two names for one book. Canonical coverage compares labels to the
  catalogue using case and accent folding and documented aliases in the code. Esther and Daniel
  resolve to the Sacra73 identities `EST` and `DAN`.
  The audit strips Spanish editorial title wrappers and optional annotations
  from top-level general index labels. All 73 books map in both general indexes
  and the Spanish list. The English list maps 66 and lacks `1MA`, `2MA`, `BAR`,
  `JDT`, `SIR`, `TOB` and `WIS`. Coverage here means book identity, independent
  of link resolution, passage coverage, or the inclusion of additions.

### Correction ledger

| Location | Confirmed change for a future derived representation | Evidence |
| --- | --- | --- |
| `en/index.md:46`, `es/index.md:46`, `en/Gn/index.md:52`, `es/Gn/Gn-index.md:52` | Remove the single space following the chapter–verse separator. | The four occurrences share the same token structure. The whitespace-only change preserves every coordinate and the range punctuation. |
| `es/Jn/Jn-index.md:65` | Remove the single space following the chapter–verse separator. | The parallel entry at `en/Jn/Jn-index.md:65` corroborates the numeric endpoints. Preserve the Spanish separator. |

The ledger records syntactic corrections only. Applying them to a derived
representation is deferred until the relevant rights are established.
