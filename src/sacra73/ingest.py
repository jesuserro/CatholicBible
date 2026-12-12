# SPDX-License-Identifier: Apache-2.0
"""Load only the approved v0.1.1 book catalogue into schema revision 1."""

import argparse
from datetime import date

import psycopg

from sacra73 import catalogue

RELEASE_MANIFEST = (
    "https://github.com/jesuserro/sacra73/releases/download/v0.1.1/manifest.json"
)
RELEASE_DIGESTS = {
    "books.csv": "1cdd2dda5dd50ad8025ff613e3840906c99a74fe84879f7b9269d80aab8d9a22",
    "books.json": "4754c63088fef4100603e83cbada7d5312350010d4587da54a9ee1e3094bd651",
}
CANON = catalogue.ID_NAMESPACE


def load_catalogue(conn: psycopg.Connection[tuple[object, ...]]) -> None:
    files = catalogue.export_files()
    if any(
        catalogue.sha256(files[name]) != digest
        for name, digest in RELEASE_DIGESTS.items()
    ):
        raise ValueError("catalogue projections differ from the v0.1.1 release")
    books = catalogue.load_books(
        (catalogue.ROOT / "src/sacra73/books.tsv").read_bytes()
    )
    # Check the precise bytes being inserted even if the input changed during export.
    if catalogue.sha256(catalogue.json_bytes(books)) != RELEASE_DIGESTS["books.json"]:
        raise ValueError("catalogue input changed during validation")

    source_id = catalogue.SOURCE_ID
    version = catalogue.DATASET_VERSION
    revision = (version, catalogue.APPROVED_SHA256, RELEASE_MANIFEST)
    approvals = [
        (
            fmt,
            catalogue.LICENSE,
            catalogue.APPROVAL["reviewer"],
            date.fromisoformat(catalogue.APPROVAL["date"]),
            catalogue.APPROVAL["scope"],
        )
        for fmt in ("CSV", "JSON")
    ]
    members = [
        (book["id"], book["position"], book["testament"], source_id, version)
        for book in books
    ]
    names = [
        (book["id"], language, label)
        for book in books
        for language, label in (("en", book["en"]), ("es", book["es"]))
    ]

    with conn.transaction(), conn.cursor() as cur:
        # Serialize first loads and retries, releasing the lock on commit or rollback.
        cur.execute("SELECT pg_advisory_xact_lock(730201)")
        cur.execute(
            "INSERT INTO source.revision VALUES (%s, %s, %s, %s)"
            " ON CONFLICT DO NOTHING",
            (source_id, *revision),
        )
        cur.execute(
            "SELECT version, sha256, provenance_uri"
            " FROM source.revision WHERE source_id = %s",
            (source_id,),
        )
        if cur.fetchall() != [revision]:
            raise ValueError("conflicting catalogue source revision")

        cur.executemany(
            "INSERT INTO source.publication_approval"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)"
            " ON CONFLICT DO NOTHING",
            [(source_id, version, *approval) for approval in approvals],
        )
        cur.execute(
            "SELECT format, license, reviewer, decided_on, scope"
            " FROM source.publication_approval WHERE source_id = %s AND version = %s",
            (source_id, version),
        )
        if set(cur.fetchall()) != set(approvals):
            raise ValueError("conflicting catalogue rights approval")

        cur.executemany(
            "INSERT INTO scripture.book VALUES (%s) ON CONFLICT DO NOTHING",
            [(member[0],) for member in members],
        )
        cur.executemany(
            "INSERT INTO scripture.canon_member VALUES (%s, %s, %s, %s, %s, %s)"
            " ON CONFLICT DO NOTHING",
            [(CANON, *member) for member in members],
        )
        cur.execute(
            "SELECT book_id, position, testament, source_id, source_version"
            " FROM scripture.canon_member WHERE canon_id = %s",
            (CANON,),
        )
        if set(cur.fetchall()) != set(members):
            raise ValueError("conflicting catalogue membership")

        cur.executemany(
            "INSERT INTO scripture.book_name VALUES (%s, %s, %s, %s)"
            " ON CONFLICT DO NOTHING",
            [(CANON, *name) for name in names],
        )
        cur.execute(
            "SELECT book_id, language, label FROM scripture.book_name"
            " WHERE canon_id = %s",
            (CANON,),
        )
        if set(cur.fetchall()) != set(names):
            raise ValueError("conflicting catalogue names")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--port", required=True, type=int, help="published loopback PostgreSQL port"
    )
    args = parser.parse_args()
    with psycopg.connect(
        host="127.0.0.1",
        port=args.port,
        dbname="sacra73",
        user="s73_ingest",
        connect_timeout=5,
    ) as conn:
        load_catalogue(conn)


if __name__ == "__main__":
    main()
