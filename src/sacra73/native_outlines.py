# SPDX-License-Identifier: Apache-2.0
"""Recover the pinned WEBC outline privately and stage cleared WEBC JSON."""

import argparse
import re
import tomllib
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import LiteralString

import psycopg
from psycopg import Connection, sql
from psycopg.types.json import Jsonb

from sacra73 import webc, webc_candidate, webc_load, webc_promote, webc_verify
from sacra73.catalogue import json_bytes

OUTLINE = "eng-web-c-native"
CLEARED_JSON_SHA256 = "898442079c852c265466e064704a8678ab2fb96e609b97cd2a9d0c314d55356d"
REASON = "Recover source headings from the pinned USFM archive"
ROOT = Path(__file__).resolve().parents[2]
MARKER = re.compile(rb"^\\(s1|ms1|is1|d|sp|toc1|io[0-9]*)[ \r\n]")
CANONICAL = {"s1": 5, "ms1": 5, "is1": 2, "d": 138, "sp": 33, "toc1": 73}
FRONT = {"is1": 7, "toc1": 1}
type Row = tuple[object, ...]


@dataclass(frozen=True)
class Marker:
    name: str
    start: int
    end: int


@dataclass(frozen=True)
class Snapshot:
    markers: list[Row]
    sections: list[Row]
    passages: list[Row]
    spans: list[Row]
    links: list[Row]

    def rows(self) -> tuple[list[Row], ...]:
        return self.markers, self.sections, self.passages, self.spans, self.links

    def digest(self) -> str:
        return webc.digest(json_bytes(self.rows()))


def scan(raw: bytes) -> list[Marker]:
    result: list[Marker] = []
    for line in webc.LINE.finditer(raw):
        match = MARKER.match(line[0])
        if match:
            result.append(Marker(match[1].decode("ascii"), *line.span()))
    return result


def recover(archive: Path, usfx: Path) -> tuple[list[webc.Book], Snapshot]:
    books, _ = webc.parse(archive)
    members = webc.read_archive(archive, webc.DIGEST)
    if webc_verify.compare_usfx(usfx, books) != {
        "matched": 35408,
        "structural_matched": 139,
        "coordinate_differences": 0,
        "wording_differences": 0,
    }:
        raise ValueError("unexpected WEBC USFX comparison")
    webc_verify.verify_source(archive, books)
    canonical: Counter[str] = Counter()
    snapshot = Snapshot([], [], [], [], [])
    front = next(name for name in members if name.startswith("00-FRT"))
    if Counter(marker.name for marker in scan(members[front])) != FRONT:
        raise ValueError("unexpected front matter inventory")
    for book in books:
        found = scan(members[book.member])
        canonical.update(marker.name for marker in found)
        recover_book(book, found, snapshot)
    if canonical != CANONICAL:
        raise ValueError("unexpected canonical marker inventory")
    return books, snapshot


def recover_book(book: webc.Book, found: list[Marker], snapshot: Snapshot) -> None:
    native = book.units[0].native_book
    structural = {unit.offset: unit for unit in book.structural}
    # Sirach's prayer heading is a p marker already recovered as structural text.
    found = sorted(
        [
            *found,
            *(
                Marker("p", u.offset, u.end)
                for u in structural.values()
                if u.marker == "p"
            ),
        ],
        key=lambda marker: marker.start,
    )
    headings = [m for m in found if m.name in {"s1", "ms1"}]
    major = None
    for marker in found:
        unit = structural.get(marker.start)
        if marker.name in {"d", "p"} and (
            unit is None or (unit.marker, unit.end) != (marker.name, marker.end)
        ):
            raise ValueError("marker disagrees with structural text offsets")
        rights = "approved-native-text" if unit else "private-metadata"
        snapshot.markers.append(
            (*webc_load.KEY, native, marker.start, marker.end, marker.name, rights)
        )
        if marker.name in {"sp", "toc1"}:
            continue
        position = len(snapshot.sections) + 1
        section_id = f"{native}:{marker.name}:{marker.start}"
        evidence = {
            "source": webc.SOURCE,
            "source_revision": webc.REVISION,
            "member": book.member,
            "member_sha256": book.sha256,
            "marker": marker.name,
            "start_byte": marker.start,
            "end_byte": marker.end,
            "rights": rights,
        }
        parent = major if marker.name == "d" else None
        snapshot.sections.append((section_id, position, parent, evidence))
        if marker.name == "ms1":
            major = position
        if unit is not None:
            add_passage(snapshot, section_id, [], unit)
        elif marker.name != "is1":
            following = [u for u in book.units if u.offset >= marker.end]
            if not following:
                raise ValueError("heading without following text")
            limit = next(
                (
                    m.start
                    for m in headings
                    if m.name == marker.name and m.start > marker.start
                ),
                None,
            )
            range_units = [
                u
                for u in following
                if (limit is None or u.offset < limit)
                and (marker.name == "ms1" or u.chapter == following[0].chapter)
            ]
            if not range_units:
                raise ValueError("heading without an inferred range")
            add_passage(snapshot, section_id, range_units, None)


def add_passage(
    snapshot: Snapshot,
    section_id: str,
    units: list[webc.Unit],
    structural: webc.StructuralUnit | None,
) -> None:
    passage_id = f"{OUTLINE}/{webc.REVISION}/{section_id}"
    snapshot.passages.append((passage_id, *webc_load.KEY))
    if structural:
        snapshot.spans.append((passage_id, 1, *webc_load.KEY, None, structural.locator))
    else:
        snapshot.spans.extend(
            (passage_id, idx, *webc_load.KEY, unit.locator, None)
            for idx, unit in enumerate(units, 1)
        )
    basis = "explicit" if structural else "inferred"
    snapshot.links.append((section_id, 1, passage_id, basis, basis))


def expect(
    conn: Connection[Row], query: LiteralString, params: Row, rows: list[Row]
) -> None:
    if conn.execute(query, params).fetchall() != rows:
        raise ValueError("stored native outline conflicts with exact recovered records")


def load(
    conn: Connection[Row],
    books: list[webc.Book],
    snapshot: Snapshot,
    *,
    reviewer: str,
    reviewed_on: date,
    dry_run: bool,
) -> bool:
    """Load an owner-reviewed recovery, or verify it with a rolled-back trial."""
    key = (OUTLINE, 1)
    with conn.transaction(force_rollback=dry_run):
        conn.execute("SET LOCAL statement_timeout = '45s'")
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (OUTLINE,)
        )
        webc_load.load(conn, books, verify_only=True)
        existing = conn.execute(
            "SELECT kind FROM outline.identity WHERE outline_id = %s", key[:1]
        ).fetchone()
        revision = (None, snapshot.digest(), REASON, reviewer, reviewed_on, "private")
        if existing is None:
            conn.execute("INSERT INTO outline.identity VALUES (%s, 'native')", key[:1])
            tables = (
                ("outline", "marker", snapshot.markers),
                (
                    "outline",
                    "section",
                    [(*key, *row[:3], Jsonb(row[3])) for row in snapshot.sections],
                ),
                ("scripture", "native_passage", snapshot.passages),
                ("scripture", "native_passage_span", snapshot.spans),
                (
                    "outline",
                    "section_passage",
                    [(*key, *row) for row in snapshot.links],
                ),
            )
            with conn.cursor() as cursor:
                for schema, table, rows in tables:
                    with cursor.copy(
                        sql.SQL("COPY {} FROM STDIN").format(
                            sql.Identifier(schema, table)
                        )
                    ) as copy:
                        for row in rows:
                            copy.write_row(row)
            conn.execute(
                "INSERT INTO outline.revision VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (*key, *revision),
            )
        elif existing != ("native",):
            raise ValueError("outline identity conflicts with the native recovery")
        verify_records(conn, snapshot, revision)
        conn.execute("SET CONSTRAINTS ALL IMMEDIATE")
    return existing is None


def verify_records(conn: Connection[Row], snapshot: Snapshot, revision: Row) -> None:
    key = (OUTLINE, 1)
    expect(
        conn,
        """
        SELECT predecessor, content_sha256, reason, reviewer, reviewed_on, rights
        FROM outline.revision WHERE (outline_id, revision) = (%s,%s)
        """,
        key,
        [revision],
    )
    expect(
        conn,
        """
        SELECT section_id, position, parent_position, evidence FROM outline.section
        WHERE (outline_id, revision) = (%s,%s) ORDER BY position
        """,
        key,
        snapshot.sections,
    )
    expect(
        conn,
        """
        SELECT section_id, language, wording FROM outline.title
        WHERE (outline_id, revision) = (%s,%s)
        """,
        key,
        [],
    )
    expect(
        conn,
        """
        SELECT section_id, position, passage_id, start_basis, end_basis
        FROM outline.section_passage WHERE (outline_id, revision) = (%s,%s)
        ORDER BY section_id COLLATE "C", position
        """,
        key,
        sorted(snapshot.links),
    )
    expect(
        conn,
        """
        SELECT * FROM scripture.native_passage
        WHERE left(passage_id, length(%s)) = %s
        ORDER BY passage_id COLLATE "C"
        """,
        (OUTLINE + "/", OUTLINE + "/"),
        sorted(snapshot.passages),
    )
    expect(
        conn,
        """
        SELECT s.* FROM scripture.native_passage_span s
        WHERE left(passage_id, length(%s)) = %s
        ORDER BY passage_id COLLATE "C", position
        """,
        (OUTLINE + "/", OUTLINE + "/"),
        sorted(snapshot.spans),
    )
    expect(
        conn,
        """
        SELECT * FROM outline.marker
        WHERE (edition_id, source_id, source_version) = (%s,%s,%s)
        ORDER BY native_book COLLATE "C", start_byte
        """,
        webc_load.KEY,
        sorted(snapshot.markers),
    )


def export_candidate(out: Path, books: list[webc.Book]) -> None:
    """Stage only the existing approved WEBC JSON projection."""
    with (ROOT / "docs/sources.toml").open("rb") as stream:
        approval = webc_promote.require_approval(tomllib.load(stream))
    data = json_bytes(
        {
            "edition": webc_candidate.EDITION_DATA,
            "native_units": list(webc_candidate.projection(books)),
        }
    )
    if webc.digest(data) != CLEARED_JSON_SHA256:
        raise PermissionError("projection differs from the cleared WEBC JSON")
    manifest = json_bytes(
        {
            "approval": approval,
            "source": webc.SOURCE,
            "notice": webc_candidate.NOTICE,
            "outlines": "HOLD",
            "artifacts": {
                "webc.json": {"sha256": webc.digest(data), "bytes": len(data)}
            },
        }
    )
    webc_candidate.private_directory(out)
    (out / "webc.json").write_bytes(data)
    (out / "manifest.json").write_bytes(manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("usfm", type=Path)
    parser.add_argument("usfx", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--reviewer")
    parser.add_argument("--reviewed-on", type=date.fromisoformat)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if args.apply and not args.port:
        parser.error("--apply requires a database port")
    if args.port and not (args.reviewer and args.reviewed_on):
        parser.error("database recovery requires --reviewer and --reviewed-on")
    books, snapshot = recover(args.usfm, args.usfx)
    print(
        f"markers={len(snapshot.markers)} sections={len(snapshot.sections)} "
        f"spans={len(snapshot.spans)} sha256={snapshot.digest()}"
    )
    if args.port:
        with psycopg.connect(
            host="127.0.0.1",
            hostaddr="127.0.0.1",
            port=args.port,
            dbname="sacra73",
            user="s73_owner",
            connect_timeout=5,
        ) as conn:
            inserted = load(
                conn,
                books,
                snapshot,
                reviewer=args.reviewer,
                reviewed_on=args.reviewed_on,
                dry_run=not args.apply,
            )
            print(
                f"{'committed' if args.apply else 'dry-run'}: "
                f"{'inserted' if inserted else 'verified existing'}"
            )
    if args.candidate:
        export_candidate(args.candidate, books)


if __name__ == "__main__":
    main()
