# SPDX-License-Identifier: Apache-2.0
"""Transactional load of pinned WEBC records through the existing Psycopg stack."""

import argparse
import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import LiteralString

import psycopg
from psycopg import sql

from sacra73.catalogue import json_bytes
from sacra73.webc import (
    DIGEST,
    EDITION,
    LANGUAGE,
    REVISION,
    SOURCE,
    TITLE,
    URL,
    Book,
    parse,
)

KEY = ("webc", SOURCE, REVISION)
VERSIFICATION = ("webc-usfm", REVISION)
SILVER_SHA256 = "50a490d004bb7bc5e7e02556375518b63871d4f7966397187b22d6db352ac8c1"
STRUCTURAL_SHA256 = "2be41b1aebf2b0e2ec06e93edf632bcdc9c1893f40c7eccd59a03dd99494c668"
METADATA = (DIGEST, TITLE, LANGUAGE, EDITION)
Connection = psycopg.Connection[tuple[object, ...]]
Row = tuple[object, ...]


def authorize(conn: Connection) -> None:
    """Register the exact archive from the migration owner in a fresh transaction."""
    with conn.transaction():
        conn.execute(
            "INSERT INTO source.revision VALUES (%s, %s, %s, %s)",
            (*KEY[1:], DIGEST, URL),
        )
        conn.execute(
            "INSERT INTO scripture.versification VALUES (%s, %s, %s, %s)",
            (*VERSIFICATION, *KEY[1:]),
        )
        conn.execute(
            "INSERT INTO scripture.edition VALUES (%s, %s, %s, %s, %s)",
            (*KEY, *VERSIFICATION),
        )
        conn.execute(
            "INSERT INTO source.ingestion_authorization VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (*KEY, *METADATA),
        )


def records(books: Sequence[Book]) -> tuple[list[Row], list[Row], list[Row]]:
    book_rows: list[Row] = []
    chapters: list[Row] = []
    units: list[Row] = []
    for book in books:
        native = book.units[0].native_book
        book_rows.append(
            (
                *KEY,
                native,
                book.units[0].book,
                book.position,
                book.member,
                book.sha256,
            )
        )
        chapters.extend(
            (*KEY, native, label, i) for i, label in enumerate(book.chapters, 1)
        )
        units.extend(
            (
                *KEY,
                native,
                u.chapter,
                u.locator,
                u.label,
                u.first,
                u.first_segment,
                u.last,
                u.last_segment,
                u.position,
                u.offset,
                u.end,
                u.wording,
            )
            for u in book.units
        )
    return book_rows, chapters, units


TABLES: tuple[tuple[str, LiteralString], ...] = (
    ("native_book", "source_position"),
    ("native_chapter", 'native_book COLLATE "C", position'),
    ("native_unit", 'native_book COLLATE "C", position'),
)


def structural_records(books: Sequence[Book]) -> list[Row]:
    return [
        (
            *KEY,
            u.native_book,
            u.chapter,
            u.locator,
            u.kind,
            u.marker,
            u.offset,
            u.end,
            u.wording,
        )
        for book in sorted(books, key=lambda b: b.units[0].native_book)
        for u in book.structural
    ]


def snapshot_digest(groups: Sequence[list[Row]]) -> str:
    hasher = hashlib.sha256()
    for rows in groups:
        for row in rows:
            hasher.update(json_bytes(row))
    return hasher.hexdigest()


@dataclass(frozen=True)
class LoadResult:
    inserted: bool
    source_sha256: str
    database_sha256: str
    copy_seconds: float
    structural_sha256: str
    database_structural_sha256: str


def load(
    conn: Connection, books: Sequence[Book], *, verify_only: bool = False
) -> LoadResult:
    expected = records(books)
    expected[1].sort(key=lambda row: (str(row[3]), int(str(row[5]))))
    expected[2].sort(key=lambda row: (str(row[3]), int(str(row[11]))))
    source_digest = snapshot_digest(expected)
    if source_digest != SILVER_SHA256:
        raise ValueError("unrecognized WEBC Silver snapshot")
    structural = structural_records(books)
    structural_digest = snapshot_digest((structural,))
    if structural_digest != STRUCTURAL_SHA256:
        raise ValueError("unrecognized WEBC structural snapshot")
    expected_all = (*expected, structural)
    tables: tuple[tuple[str, LiteralString], ...] = (
        *TABLES,
        ("native_structural_unit", 'native_book COLLATE "C", start_byte'),
    )
    with conn.transaction():
        conn.execute("SET LOCAL statement_timeout = '45s'")
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", ("/".join(KEY),)
        )
        authorization = conn.execute(
            """
            SELECT a.archive_sha256, a.title, a.language, a.edition_version, r.sha256,
                   r.provenance_uri, e.versification_id, e.versification_version
            FROM source.ingestion_authorization a
            JOIN source.revision r
              ON (a.source_id, a.source_version) = (r.source_id, r.version)
            JOIN scripture.edition e ON (a.edition_id, a.source_id, a.source_version)
                                     = (e.edition_id, e.source_id, e.source_version)
            WHERE (a.edition_id, a.source_id, a.source_version) = (%s,%s,%s)
            """,
            KEY,
        ).fetchone()
        if authorization != (*METADATA, DIGEST, URL, *VERSIFICATION):
            raise PermissionError(
                "missing or incompatible WEBC ingestion authorization"
            )

        def read_table(table: str, order: LiteralString) -> list[Row]:
            return conn.execute(
                sql.SQL(
                    "SELECT * FROM {}"
                    " WHERE (edition_id, source_id, source_version) = (%s,%s,%s)"
                    " ORDER BY {}"
                ).format(sql.Identifier("scripture", table), sql.SQL(order)),
                KEY,
            ).fetchall()

        actual = tuple(read_table(table, order) for table, order in tables)
        inserted = not verify_only and not any(actual)
        copy_seconds = 0.0
        if inserted:
            started = perf_counter()
            with conn.cursor() as cursor:
                for (table, _), rows in zip(tables, expected_all, strict=True):
                    with cursor.copy(
                        sql.SQL("COPY {} FROM STDIN").format(
                            sql.Identifier("scripture", table),
                        )
                    ) as copy:
                        for row in rows:
                            copy.write_row(row)
            copy_seconds = perf_counter() - started
            actual = tuple(read_table(table, order) for table, order in tables)
        if actual != expected_all:
            raise ValueError(
                "stored WEBC revision conflicts with the exact source records"
            )
        target_digest = snapshot_digest((actual[0], actual[1], actual[2]))
        return LoadResult(
            inserted,
            source_digest,
            target_digest,
            copy_seconds,
            structural_digest,
            snapshot_digest((actual[3],)),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument(
        "--authorize", action="store_true", help="register the exact archive as owner"
    )
    args = parser.parse_args()
    books, _ = parse(args.archive)
    with psycopg.connect(
        host="127.0.0.1",
        hostaddr="127.0.0.1",
        port=args.port,
        dbname="sacra73",
        user="s73_owner" if args.authorize else "s73_ingest",
        connect_timeout=5,
    ) as conn:
        if args.authorize:
            authorize(conn)
        else:
            print(load(conn, books))


if __name__ == "__main__":
    main()
