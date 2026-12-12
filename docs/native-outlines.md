# WEBC native outline recovery

The native outline reflects sparse source structure. The pinned USFM archive
contains five section headings (`s1`), five major section headings (`ms1`),
two introduction headings (`is1`), 138 descriptive or acrostic titles (`d`),
33 speaker markers (`sp`) and 73 long table-of-contents titles (`toc1`) in
canonical members. No `io*` markers occur there. The excluded FRT member
contains seven `is1` and one `toc1`. Its evidence stays in the archive.
The approved Sirach 51 heading is a separate `p` marker. The loader reuses
the existing 139 structural text records by reference.

Evidence records carry half-open raw byte positions, including line endings,
in archive-member order. Section evidence identifies the member by name and
SHA-256. A Psalm title or the Sirach prayer heading links explicitly to its
existing unnumbered unit. A Psalm major heading links to the following
numbered units up to the next major heading or book end. Psalm titles nest
under the preceding major heading. A regular section heading links to
following units within the chapter up to the next comparable heading.
These text boundaries are inferred. The 138 Psalm titles are structural text anchors only. They imply neither
Psalm-wide nor acrostic ranges. The outline makes no claim to complete
segmentation. Exactly two `is1` sections are classified as introductions
with source locations and zero passage links. Speaker and catalogue labels are retained as private marker
metadata. Auxiliary heading wording stays in the pinned archive.

## Rehearsal and recovery

Keep archives and candidate files out of Git. Use the exact digests in
[WEBC source review](webc.md). Run this command against a disposable migrated
database with the existing catalogue and pinned WEBC loaded, supplying
owner credentials through the operator's local session. Omitting the port
runs archive recovery and digest checks alone.

```bash
PYTHONPATH=src uv run --no-sync python -m sacra73.native_outlines \
  "$USFM_ARCHIVE" "$USFX_ARCHIVE" --port "$TEST_PORT" \
  --reviewer "Disposable test reviewer" --reviewed-on 2026-12-12
```

The database rehearsal runs in a rollback transaction. Add `--apply` to persist
the reviewed recovery. A repeat with identical input and review metadata verifies
exact stored records and creates no revision. The loader refuses conflicts and
requires the revision-2 WEBC records to match the pinned source before it writes.

Before canonical activation, obtain Director approval for the exact revision and
review record. Follow the [PostgreSQL operations guide](postgresql.md) to create a
private pre-upgrade custom-format backup. Restore it to a disposable database
with the same roles and database ACLs. Run Liquibase through 003, rehearse and
apply the outline, repeat the loader and restore a post-upgrade backup. Verify
the review record, hashes, source fidelity and owner-only outline access.
For approval of the live operation, retain the two backup checksums and the
disposable verification record. Recover using a verified backup and the
Director's activation procedure.

## Export review

`--candidate .webc/<new-directory>` stages the outline dataset privately.
The directory contains `outline.json`, `outline-manifest.json`, `NOTICE.txt`
and `SHA256SUMS`. Run `sha256sum -c SHA256SUMS` from that directory to
verify the three covered files.

The [source registry](sources.toml) records the Director's approval for JSON
from the exact USFM archive and recovered snapshot, with USFX pinned as
independent validation. Project factual metadata is CC0-1.0. Sacra73's
original boundaries with `boundary_origin: sacra73-inference` are CC-BY-4.0.
Attribute inference to Sacra73. All source wording, notes, front matter,
archive members and Navarra material are excluded. The manifest links to the
separately released WEBC wording dataset and retains eBible.org attribution,
publisher terms and trademark notice. Release publication requires a separate
decision. The planned outline manifest URL identifies the candidate asset.

Marker offsets locate raw USFM lines within their native book. Positions in
the marker array are one-based in source order. Sections reference these
positions and carry a separate section position for hierarchy. Links
reference section and passage IDs. A passage contains ordered, typed locators
for WEBC numbered or structural units, which resolve in the linked dataset.

Marker meanings follow the USFM specification.
[Section headings](https://docs.usfm.bible/usfm/3.1.2/para/titles-sections/s.html) ·
[Major sections](https://docs.usfm.bible/usfm/3.2/para/titles-sections/ms.html) ·
[Introduction sections](https://docs.usfm.bible/usfm/latest/para/introductions/is.html) ·
[Descriptive titles](https://docs.usfm.bible/usfm/latest/para/titles-sections/d.html) ·
[Speaker identification](https://docs.usfm.bible/usfm/3.1/para/titles-sections/sp.html) ·
[Book names](https://docs.usfm.bible/usfm/latest/para/identification/toc.html)
