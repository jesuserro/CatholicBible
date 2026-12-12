# World English Bible (Catholic)

## Source snapshot

| Field | Verified value |
| --- | --- |
| Publisher and source ID | eBible.org, `eng-web-c` |
| Edition version | 2020 stable text edition |
| Language | `en-US`, based on the distributor’s American dialect label |
| Source revision | 2026-12-07 from the source-files date in bundled `copr.htm` |
| Build date | 2026-12-08 from bundled `copr.htm` |
| Acquisition | 2026-12-12 UTC, HTTPS GET 200 |
| USFM archive | 3,090,455 bytes, SHA-256 `69d34bc4ecbc086aa966abc71ee1513ffe95dbfd5a3a410eddd7896b1b7c019b` |
| USFX comparison archive | 3,316,297 bytes, SHA-256 `595c5fe0d9aa27ce59b424828f96d7fcb25a752cdbd76228b6b9936af9308a00` |

The [official edition listing](https://ebible.org/find/show.php?id=eng-web-c)
links the [USFM archive](https://ebible.org/Scriptures/eng-web-c_usfm.zip) and
[USFX comparison archive](https://ebible.org/Scriptures/eng-web-c_usfx.zip).
The revision identifies this source date and digest. An update to the edition
requires a new review. The date alone does not distinguish archive bytes.

## Inventory and rights

The pinned USFM package contains 74 USFM files, `copr.htm`, `keys.asc`,
`signature.txt.asc` and `gentiumplus.css`. It includes one front matter file
and 73 Scripture books. There are no image or font files. `copr.htm` references
an external certification image. `gentiumplus.css` refers to external fonts.
Retain the complete archive, including the original notice and signature
materials. The SHA-256 pin verifies byte identity. No signature trust decision
is asserted.

The publisher dedicates the Bible text to the Public Domain and allows broad
redistribution, including format conversion. “World English Bible” is a
trademark of eBible.org. Use the mark only for unchanged Bible wording.
The private candidate retains the source identity and terms in its manifest
and notice. [Publisher’s terms](https://ebible.org/eng-web-c/copyright.htm)

On 2026-12-12 the Sacra73 Director approved the numbered verse wording
and native locators of this exact revision, and approved the independently
reconciled Psalm `\d` units and Sirach 51 prayer heading. The scope covers
Markdown, TXT, CSV, JSON, JSONL, SQL and PostgreSQL custom format, including
gzip and ZIP. The [source registry](sources.toml) binds the decision to the
archive, dataset and structural digest. Sacra73-authored factual book
mappings and coverage and artifact metadata are separately CC0-1.0.
The v0.1.1 bilingual catalogue retains its separate CSV and JSON scope.
The WEBC downloads do not embed its bilingual names.

The approved projection includes 35,408 numbered units and 139 unnumbered
native structural units. The 138 Psalm `\d` units comprise 116
superscriptions and 22 acrostic titles within Psalm 119. Sirach 51
contributes one `\p` prayer heading before the first numbered verse.

The edition listing includes Psalm 23’s superscription in its quotation,
and USFM describes `\d` as a descriptive title or Hebrew subtitle.
The pinned USFX matches each Psalm title’s display wording exactly after
trimming format padding. It also matches its chapter and the count of
preceding numbered units within that chapter. [Edition listing](https://ebible.org/find/show.php?id=eng-web-c) · [USFM descriptive title](https://ubsicap.github.io/usfm/v3.0.0/titles_headings/index.html#d)

Sirach 51’s English heading appears before verse 1 in the official WEBC
chapter, and the USFX and USFM agree in wording and placement. The
corresponding Greek prayer title appears before the numbered verse in the
Greek Septuagint text distributed by eBible.org. This supports classifying
the WEBC line as a transmitted prayer title within the text, with the
publisher’s unnumbered placement preserved. [WEBC Sirach 51](https://ebible.org/eng-web-c/SIR51.htm) · [Greek Sirach 51](https://ebible.org/pdf/grcbrent/grcbrent_SIR.pdf#page=117)

Other unnumbered markers with nonblank payload in the 73 Scripture
members remain private. Counts include 73 `h`, 219 `toc1–3`, 117
`mt1–3`, 10 `ip`, 2 `is1`, 5 `ms1`, 5 `s1`, 33 `sp`, one
`cl`, one `pc` and 65 `ide`. These cover book metadata, introductions,
heading and speaker candidates, and encoding declarations. The 73 source
identifier lines supply native book codes, with their remaining metadata
kept in the raw members. Speaker labels,
section and chapter headings and other possible structural text still
need separate interpretation and rights review. Both pinned archives,
front matter, auxiliary files, notes and cross-references remain private.
The scope covers the numbered units and the 139 reviewed structural
units across the 73 books.

## Reconciliation

The USFM package uses `ESG` and `DAG` for the Catholic expanded versions.
They map to the Sacra73 `EST` and `DAN` book identities while retaining
the native IDs. Esther has 10 chapters and 205 units; Daniel has 14
chapters and 530 units. Baruch contains six chapters and 213 units. There
is no distinct `LJE` member. The publisher orders some books differently
from the project catalogue. The loader stores source order and uses the
existing canon for project order.

The 46 Old Testament and 27 New Testament members contain 1,328 chapters
and 35,408 native units. Five ranges remain single units. This revision
has no labeled subverse segments and no verse zero. It has 29 numbered
units with empty projected wording. The interior gaps in printed numbering
are `ESG.4.6`, `ESG.9.5` and `ESG.9.30`. A gap records absent labels in this
revision and carries no cross-edition equivalence or missing-text inference.

The parser checks marker grammar and balanced inline markup for the pinned
Scripture books. It preserves Unicode spelling and punctuation, retains
newlines between text-bearing verse continuations and omits the exporter’s
line-end spaces. It keeps all unnumbered content in the source snapshot and projects the
139 reviewed structural units. Byte offsets point to the source
verse start and through its last text-bearing line. Intervening structural
markers can occur inside the interval. Use the full member to recover all
source structure. The parser is scoped to the pinned WEBC marker profile.

The local validation compares every chapter label, native verse marker and
start-byte location against a raw USFM inventory. An independent XML walk
matches the same 73 native books in the publisher’s USFX archive and checks
all 35,408 numbered coordinates and wordings. The numbered comparison normalizes whitespace to
account for layout differences. The full USFX package also contains non-WEBC
books, alternate Esther and Daniel, and auxiliary matter. It supplies
comparison evidence only. PostgreSQL and the release projections are
compared with the exact projected wording, including its punctuation,
Unicode and meaningful line breaks.

The existing numbered digest remains
`50a490d004bb7bc5e7e02556375518b63871d4f7966397187b22d6db352ac8c1`.
The independent structural digest is
`2be41b1aebf2b0e2ec06e93edf632bcdc9c1893f40c7eccd59a03dd99494c668`.
The structural table was added to unpublished changeset 002 before
canonical activation. Its locator is an opaque identifier scoped to the
pinned revision. Both types carry half-open original member byte offsets.
Downloads interleave the records by book and source byte position, with
unit type and marker and null numeric verse fields for unnumbered records
(empty fields in CSV). Markdown and TXT display them as unnumbered units.

## Reproduce the private review candidate

Create `.webc` with mode 0700 in the assigned worktree. If it already
exists, verify ownership and mode. Keep approved copies of both archives
in private local storage. The upstream URLs can move to a new revision.
This acquisition checks the pin and installs without replacing a previous
snapshot.

```sh
(
  set -eu
  umask 077
  mkdir -p .webc
  test ! -L .webc
  test "$(stat -c %a .webc)" = 700
  fetch() {
    kind=$1
    digest=$2
    dest=".webc/$digest.zip"
    if test -f "$dest"; then
      printf '%s  %s\n' "$digest" "$dest" | sha256sum --check
      return
    fi
    tmp=$(mktemp .webc/download.XXXXXXXX)
    trap 'rm -f -- "$tmp"' EXIT
    curl --fail --silent --show-error --location --proto '=https' \
      --connect-timeout 10 --max-time 30 --max-filesize 8000000 \
      --write-out '%{http_code} %{size_download} %{time_total} %{url_effective}\n' \
      --output "$tmp" "https://ebible.org/Scriptures/eng-web-c_${kind}.zip"
    printf '%s  %s\n' "$digest" "$tmp" | sha256sum --check
    chmod 400 "$tmp"
    ln "$tmp" "$dest"
    rm "$tmp"
    trap - EXIT
  }
  fetch usfm 69d34bc4ecbc086aa966abc71ee1513ffe95dbfd5a3a410eddd7896b1b7c019b
  fetch usfx 595c5fe0d9aa27ce59b424828f96d7fcb25a752cdbd76228b6b9936af9308a00
)
```

Run the following command for a PostgreSQL 19 smoke on the exact candidate.
Each verifies the source, loads by COPY, reruns the same revision, creates
a fresh publication-only database, builds all formats privately, and
restores and checks both SQL and custom-format dumps. Hosted CI exercises
the parser and database contracts with synthetic inputs.

```sh
uv sync --locked
S73_FULL_WEBC=1 uv run --no-sync pytest -m database -k webc_full_source -s
```

The smoke records per-member source hashes and timings in an adjacent
`candidate-….validation.json`. It validates the complete allowed file set,
creates the upload staging directory, and restores its exact SQL and
custom dump. Hosted CI exercises the parser, packaging gate and database
contracts with synthetic inputs.

To recreate staging from a verified candidate, pass the trusted candidate
manifest digest recorded by its successful smoke. Use a fresh destination
under the private `.webc` directory. The command checks the exact registry
decision, coverage and provenance, every file digest and the complete file
set before writing approved downloads.

```sh
PYTHONPATH=src uv run --no-sync python -m sacra73.webc_promote \
  .webc/candidate-ID TRUSTED_CANDIDATE_MANIFEST_SHA256 .webc/upload-ID
(cd .webc/upload-ID && sha256sum --check SHA256SUMS)
```

The downloadable set contains one deterministic Markdown ZIP (73 book
files, format metadata and both notices), five individual gzip files
(TXT, CSV, JSON, JSONL and SQL), the PostgreSQL custom dump, the manifest,
`SHA256SUMS`, `NOTICE.txt` and the CC0 legal text. The ZIP metadata describes
the source and scope without the outer manifest’s checksum of that ZIP.
Markdown links use the source locator with hyphens replacing the dots.
The CSV and JSONL files travel with the manifest and notice. SQL and the
custom dump contain only the `webc` schema. Restore the custom dump using
`--no-owner --no-acl`. Its PostgreSQL archive header includes creation time,
so its checksum identifies an individual build. Compare restored records
across builds.
