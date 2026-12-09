# SPDX-License-Identifier: Apache-2.0
import csv
import hashlib
import io
import json
import tomllib
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ID = "sacra73-book-metadata"
VERIFIERS = ["ccc-en", "ccc-es", "usfm-3.2"]
DATASET_VERSION = "0.1.0"
NOTICE_SHA256 = "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499"
# Compact lists for reviewing canon membership.
OT = frozenset(
    (  # noqa: SIM905
        "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR "
        "NEH TOB JDT ESG JOB PSA PRO ECC SNG WIS SIR ISA JER LAM BAR "
        "EZK DAG HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL 1MA "
        "2MA "
    ).split()
)
NT = frozenset(
    (  # noqa: SIM905
        "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI "
        "2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV "
    ).split()
)


class Book(TypedDict):
    position: int
    id: str
    testament: str
    en: str
    es: str


def load_books(data: bytes) -> list[Book]:
    books: list[Book] = []
    seen: set[str] = set()
    for position, line in enumerate(data.decode("utf-8").splitlines(), 1):
        book_id, en, es = line.split("\t")
        if book_id in seen:
            raise ValueError(f"duplicate book ID: {book_id}")
        if book_id not in (OT if position <= 46 else NT):
            raise ValueError(f"unexpected book ID at position {position}: {book_id}")
        if not en.strip() or not es.strip():
            raise ValueError(f"missing localized name for {book_id}")
        seen.add(book_id)
        books.append(
            Book(
                position=position,
                id=book_id,
                testament="OT" if book_id in OT else "NT",
                en=en,
                es=es,
            )
        )
    if len(seen) != len(OT | NT):
        raise ValueError("incomplete canon")
    return books


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode()


def candidate_files() -> dict[str, bytes]:
    registry = tomllib.loads((ROOT / "docs/catalogue-sources.toml").read_text("utf-8"))
    status = "pending-director-acceptance"
    if registry.get("local_export") != {
        "allow": [SOURCE_ID],
        "publication_status": status,
    }:
        raise ValueError(
            "catalogue source is not allowlisted for local candidate export"
        )
    sources = registry["sources"]
    if set(sources) != {SOURCE_ID, *VERIFIERS}:
        raise ValueError("unexpected or missing source in catalogue registry")
    data = Path(__file__).with_name("books.tsv").read_bytes()
    if sources[SOURCE_ID] != {
        "revision": DATASET_VERSION,
        "role": "project-authored-basic-metadata",
        "status": "local-candidate",
        "proposed_license": "CC0-1.0",
        "sha256": sha256(data),
        "verified_against": VERIFIERS,
    }:
        raise ValueError(
            "catalogue source revision or local rights decision is unapproved"
        )
    for key in VERIFIERS:
        source = sources[key]
        if (
            set(source) != {"status", "role", "revision", "url"}
            or source["status"] != "excluded-as-export-input"
            or source["role"] != "verification-only"
            or not source["revision"]
            or not source["url"].startswith("https://")
        ):
            raise ValueError(f"unapproved verification source: {key}")
    terms = (ROOT / "LICENSES/CC0-1.0.txt").read_bytes()
    if sha256(terms) != NOTICE_SHA256:
        raise ValueError("missing or changed CC0 terms")

    books = load_books(data)
    csv_output = io.StringIO(newline="")
    writer = csv.DictWriter(
        csv_output, fieldnames=list(Book.__annotations__), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(books)
    software = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    files = {
        "books.csv": csv_output.getvalue().encode(),
        "books.json": json_bytes(books),
        "CC0-1.0.txt": terms,
        "NOTICE.txt": (
            b"Sacra73 book metadata. Proposed designation: CC0-1.0.\n"
            b"Local review candidate. Publication and CC0 designation "
            b"pending Director acceptance.\n"
        ),
        "manifest.json": json_bytes(
            {
                "software_version": software["project"]["version"],
                "dataset_version": DATASET_VERSION,
                "schema_version": 1,
                "publication_status": status,
                "proposed_license": "CC0-1.0",
                "coverage": {"OT": 46, "NT": 27, "languages": ["en", "es"]},
                "source": SOURCE_ID,
                "sources": sources,
                "formats": {"books.csv": "CSV", "books.json": "JSON"},
            }
        ),
    }
    files["SHA256SUMS"] = "".join(
        f"{sha256(content)}  {name}\n" for name, content in sorted(files.items())
    ).encode()
    return files


def main() -> None:
    files = candidate_files()
    directory = ROOT / "dist" / "catalogue"
    directory.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (directory / name).write_bytes(content)


if __name__ == "__main__":
    main()
