# SPDX-License-Identifier: Apache-2.0
"""Build private WEBC projections for verification and staging."""

import csv
import gzip
import json
import stat
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from time import perf_counter

from sacra73.catalogue import json_bytes
from sacra73.webc import (
    DIGEST,
    EDITION,
    LANGUAGE,
    REVISION,
    RIGHTS_URL,
    SOURCE,
    TITLE,
    URL,
    Book,
    StructuralUnit,
    Unit,
    digest,
)
from sacra73.webc_load import SILVER_SHA256, STRUCTURAL_SHA256, Connection

VERSION = "0.3.0"
DATASET = "0.2.0"
FORMATS = ("Markdown", "TXT", "CSV", "JSON", "JSONL", "SQL", "PostgreSQL custom")
SCOPE = (
    "WEBC numbered verses, Psalm d titles and Sirach 51 p heading with native locators"
)
METADATA_SCOPE = "Sacra73 book mappings, artifact and coverage metadata"
TERMS = "Public Domain"
NOTICE = (
    "Bible text from eBible.org, the World English Bible (Catholic), dedicated to "
    "the Public Domain. World English Bible is a trademark of eBible.org. "
    "Use the trademark only for unchanged Bible wording. "
    f"Publisher terms: {RIGHTS_URL}\n"
    "Coverage includes numbered units, Psalm descriptive and acrostic titles, "
    "and the Sirach 51 prayer heading."
)
EDITION_DATA = {
    "edition_id": "webc",
    "title": TITLE,
    "language": LANGUAGE,
    "edition_version": EDITION,
    "revision": REVISION,
    "source": SOURCE,
    "archive_sha256": DIGEST,
    "source_url": URL,
    "notice": NOTICE,
}


def private_directory(path: Path) -> None:
    root = Path(__file__).resolve().parents[2] / ".webc"
    if (
        root.is_symlink()
        or not root.is_dir()
        or root.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO)
        or path.parent.resolve() != root
    ):
        raise ValueError(
            "candidate output must be directly under the private .webc directory"
        )
    path.mkdir(mode=0o700)


FIELDS = (
    "edition_id",
    "language",
    "edition_version",
    "revision",
    "native_book",
    "book",
    "source_book_position",
    "chapter",
    "label",
    "locator",
    "first_verse",
    "first_segment",
    "last_verse",
    "last_segment",
    "position",
    "wording",
    "unit_type",
    "marker",
    "start_byte",
    "end_byte",
)
Value = str | int | None


def source_order(book: Book) -> list[Unit | StructuralUnit]:
    return sorted([*book.units, *book.structural], key=lambda unit: unit.offset)


def display_label(unit: Unit | StructuralUnit) -> str:
    if isinstance(unit, Unit):
        return unit.label
    return unit.kind.replace("-", " ").capitalize()


def projection(books: list[Book]) -> Iterator[dict[str, Value]]:
    for book in books:
        for unit in source_order(book):
            numbered = isinstance(unit, Unit)
            yield dict(
                zip(
                    FIELDS,
                    (
                        "webc",
                        LANGUAGE,
                        EDITION,
                        REVISION,
                        unit.native_book,
                        unit.book,
                        book.position,
                        unit.chapter,
                        unit.label if numbered else None,
                        unit.locator,
                        unit.first if numbered else None,
                        unit.first_segment if numbered else None,
                        unit.last if numbered else None,
                        unit.last_segment if numbered else None,
                        unit.position if numbered else None,
                        unit.wording,
                        "numbered-verse" if numbered else unit.kind,
                        "v" if numbered else unit.marker,
                        unit.offset,
                        unit.end,
                    ),
                    strict=True,
                )
            )


def write_text(out: Path, books: list[Book]) -> None:
    header = f"{TITLE} | {LANGUAGE} | {EDITION} | {SOURCE} | {REVISION}\n{NOTICE}\n\n"
    md = out / "markdown"
    md.mkdir()
    with (out / "webc.txt").open("w", encoding="utf-8", newline="\n") as plain:
        plain.write(header)
        for book in books:
            native = book.units[0].native_book
            with (md / f"{native}.md").open(
                "w", encoding="utf-8", newline="\n"
            ) as note:
                note.write(f"# {native}\n\n{header}")
                chapter = ""
                for unit in source_order(book):
                    if unit.chapter != chapter:
                        chapter = unit.chapter
                        note.write(f"\n## {chapter}\n\n")
                        plain.write(f"\n{native} {chapter}\n\n")
                    anchor = unit.locator.replace(".", "-")
                    # Keep punctuation and line breaks literal.
                    note.write(f"**{display_label(unit)}**\n\n")
                    note.writelines(
                        f"    {line}\n" for line in unit.wording.split("\n")
                    )
                    note.write(f"\n^{anchor}\n\n")
                    marker = (
                        ""
                        if isinstance(unit, Unit)
                        else f" {unit.kind} (\\{unit.marker})"
                    )
                    plain.write(f"[{unit.locator}{marker}]\n{unit.wording}\n\n")


def write_projections(out: Path, books: list[Book]) -> None:
    write_text(out, books)
    rows = list(projection(books))
    with (out / "webc.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(row.values() for row in rows)
    with (out / "webc.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    (out / "webc.json").write_bytes(
        json_bytes({"edition": EDITION_DATA, "native_units": rows})
    )
    (out / "NOTICE.txt").write_text(NOTICE + "\n", encoding="utf-8")


def write_publication_db(conn: Connection, books: list[Book]) -> None:
    """Populate only an empty disposable publication database."""
    with conn.transaction():
        if conn.execute("SELECT current_database()").fetchone() != (
            "s73_webc_candidate",
        ):
            raise ValueError("unexpected publication database")
        conn.execute("CREATE SCHEMA webc")
        conn.execute(
            "CREATE TABLE webc.edition (key text PRIMARY KEY, value text NOT NULL)"
        )
        conn.execute(
            """
            CREATE TABLE webc.native_unit (
                edition_id text NOT NULL, language text NOT NULL,
                edition_version text NOT NULL,
                revision text NOT NULL, native_book text NOT NULL, book text NOT NULL,
                source_book_position integer NOT NULL, chapter text NOT NULL,
                label text,
                locator text PRIMARY KEY, first_verse integer,
                first_segment text, last_verse integer,
                last_segment text, position integer,
                wording text NOT NULL, unit_type text NOT NULL, marker text NOT NULL,
                start_byte integer NOT NULL, end_byte integer NOT NULL
            )
            """
        )
        with conn.cursor() as cursor:
            with cursor.copy("COPY webc.edition FROM STDIN") as copy:
                for record in EDITION_DATA.items():
                    copy.write_row(record)
            with cursor.copy("COPY webc.native_unit FROM STDIN") as copy:
                for row in projection(books):
                    copy.write_row(tuple(row.values()))
        check_publication_db(conn, books)


def check_publication_db(conn: Connection, books: list[Book]) -> None:
    actual = conn.execute(
        "SELECT * FROM webc.native_unit ORDER BY source_book_position, start_byte"
    ).fetchall()
    if actual != [tuple(row.values()) for row in projection(books)]:
        raise ValueError("publication database wording or coordinates differ")
    if {
        str(key): value for key, value in conn.execute("SELECT * FROM webc.edition")
    } != EDITION_DATA:
        raise ValueError("publication database metadata differs")


def coverage(books: list[Book]) -> dict[str, object]:
    per_book: list[dict[str, object]] = []
    for book in books:
        units = book.units
        gaps: dict[str, list[int]] = {}
        for chapter in book.chapters:
            numbers = {
                n
                for u in units
                if u.chapter == chapter
                for n in range(u.first, u.last + 1)
            }
            missing = sorted(set(range(1, max(numbers) + 1)) - numbers)
            if missing:
                gaps[chapter] = missing
        per_book.append(
            {
                "native_book": units[0].native_book,
                "book": units[0].book,
                "source_position": book.position,
                "canon_position": book.canon_position,
                "chapters": len(book.chapters),
                "units": len(units),
                "structural_units": len(book.structural),
                "ranges": sum(u.first != u.last for u in units),
                "segments": sum(bool(u.first_segment or u.last_segment) for u in units),
                "verse_zero": sum(u.first == 0 for u in units),
                "empty_wording": sum(not u.wording for u in units),
                "unassigned_numbers_within_chapter": gaps,
            }
        )
    return {
        "books": len(books),
        "old_testament": sum(book.canon_position <= 46 for book in books),
        "new_testament": sum(book.canon_position > 46 for book in books),
        "chapters": sum(len(book.chapters) for book in books),
        "units": sum(len(book.units) for book in books),
        "structural_units": sum(len(book.structural) for book in books),
        "structural_by_type": dict(
            Counter(u.kind for b in books for u in b.structural)
        ),
        "by_book": per_book,
    }


def build_candidate(
    out: Path,
    books: list[Book],
    dump: Callable[[str], bytes],
) -> dict[str, float]:
    private_directory(out)
    # This entry point only stages a review candidate in a fresh private directory.
    # A missing decision is recorded per format in the manifest.
    started = perf_counter()
    write_projections(out, books)
    projection_seconds = perf_counter() - started
    started = perf_counter()
    (out / "webc.sql").write_bytes(dump("plain"))
    sql_seconds = perf_counter() - started
    started = perf_counter()
    (out / "webc.dump").write_bytes(dump("custom"))
    dump_seconds = perf_counter() - started
    started = perf_counter()
    artifacts: dict[str, dict[str, int | str]] = {}
    for path in sorted(out.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            info: dict[str, int | str] = {"bytes": len(data), "sha256": digest(data)}
            if path.name != "webc.dump":
                compressed = gzip.compress(data, compresslevel=6, mtime=0)
                relative = path.with_suffix(path.suffix + ".gz")
                relative.write_bytes(compressed)
                info.update(gzip_bytes=len(compressed), gzip_sha256=digest(compressed))
            artifacts[path.relative_to(out).as_posix()] = info
    compression_seconds = perf_counter() - started
    (out / "manifest.json").write_bytes(
        json_bytes(candidate_manifest(books, artifacts))
    )
    return {
        "projections": projection_seconds,
        "sql": sql_seconds,
        "custom_dump": dump_seconds,
        "gzip": compression_seconds,
    }


def candidate_manifest(
    books: list[Book],
    artifacts: dict[str, dict[str, int | str]],
) -> dict[str, object]:
    return {
        "software_version": VERSION,
        "database_schema_version": 2,
        "dataset_version": DATASET,
        "publication_status": "private-review-candidate",
        "edition": EDITION_DATA,
        "silver_sha256": SILVER_SHA256,
        "structural_sha256": STRUCTURAL_SHA256,
        "coverage": coverage(books),
        "compatible_catalogue": {
            "dataset_version": "0.1.0",
            "release": "v0.1.1",
            "manifest_sha256": (
                "8c980fcbe59532f43cbba6fc9b53467b7ac34efd3fdf530ed2d7953532dbf1ba"
            ),
        },
        "artifacts": artifacts,
    }
