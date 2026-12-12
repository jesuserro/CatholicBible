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

The proposed scope covers the numbered verse wording and its native locators.
The publisher’s Bible-text notice supplies no separate clearance evidence for
front matter, headings, Psalm superscriptions, speaker and section labels,
notes, cross-references, Strong’s and other attributes, CSS, fonts, keys,
signatures or certification images. These materials remain private in the
pinned archive; typography and markers stay recoverable from its bytes.
The Scripture-only scope excludes all Navarra and historical content.

Every format has a pending Director decision. The proposed public formats
are Markdown, TXT, CSV, JSON, JSONL, SQL and PostgreSQL custom dump. Confirm
the exact archive revision, verse-only scope and notices for each format.
The candidate’s own locator, book mapping and coverage metadata also need
approval for this format set. The earlier CC0-1.0 decision covers the
released bilingual catalogue only, in its approved CSV and JSON. This
candidate references that release and does not embed its bilingual names.
The Public Domain dedication for WEBC and project-authored metadata terms
are separate.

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
line-end spaces. It keeps unnumbered content in the source snapshot, including
the prayer heading before Sirach 51:1. Byte offsets point to the source
verse start and through its last text-bearing line. Intervening structural
markers can occur inside the interval. Use the full member to recover all
source structure. The parser is scoped to the pinned WEBC marker profile.

The local validation compares every chapter label, native verse marker and
start-byte location against a raw USFM inventory. An independent XML walk
matches the same 73 native books in the publisher’s USFX archive and checks
all 35,408 coordinates and wordings. The comparison normalizes whitespace to
account for layout differences. The full USFX package also contains non-WEBC
books, alternate Esther and Daniel, and auxiliary matter. It supplies
comparison evidence only. PostgreSQL and the release projections are
compared with the exact projected wording, including its punctuation,
Unicode and meaningful line breaks.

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

Run the following command twice for independent PostgreSQL 19 smoke runs.
Each verifies the source, loads by COPY, reruns the same revision, creates
a fresh publication-only database, builds all formats privately, and
restores and checks both SQL and custom-format dumps. Hosted CI exercises
the parser and database contracts with synthetic inputs.

```sh
uv sync --locked
S73_FULL_WEBC=1 uv run --no-sync pytest -m database -k webc_full_source -s
```

The generated `.webc/candidate-…` contains the exact-byte manifest,
individual media checksums and size measurements, the rights notice, and
`validation.json` with per-member source hashes and stage timings.
Markdown links use the source locator with hyphens replacing the dots.
The CSV and JSONL files travel with the manifest and notice. SQL and the
custom dump contain only the `webc` schema. Restore the custom dump using
`--no-owner --no-acl`. Its PostgreSQL archive header includes creation time,
so its checksum identifies an individual build. Compare restored records
for reproducibility across custom dumps.
