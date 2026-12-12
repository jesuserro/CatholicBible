# SPDX-License-Identifier: Apache-2.0
"""Pinned Bronze input and deterministic Silver records for eBible.org WEBC."""

import hashlib
import io
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from sacra73.catalogue import load_books

SOURCE = "eng-web-c"
EDITION = "2020 stable text edition"
TITLE = "World English Bible (Catholic)"
LANGUAGE = "en-US"
REVISION = "2026-12-07"
DIGEST = "69d34bc4ecbc086aa966abc71ee1513ffe95dbfd5a3a410eddd7896b1b7c019b"
URL = "https://ebible.org/Scriptures/eng-web-c_usfm.zip"
RIGHTS_URL = "https://ebible.org/eng-web-c/copyright.htm"
USFX_DIGEST = "595c5fe0d9aa27ce59b424828f96d7fcb25a752cdbd76228b6b9936af9308a00"
MAX_ARCHIVE = 8_000_000
MAX_MEMBER = 32_000_000
MAX_TOTAL = 40_000_000
FILE = re.compile(r"[0-9]{2}-([A-Z0-9]{3})eng-web-c\.usfm")
AUXILIARY = {"copr.htm", "keys.asc", "signature.txt.asc", "gentiumplus.css"}
BOOK_ALIASES = {"ESG": "EST", "DAG": "DAN"}
MARKER = re.compile(r"\\(\+?[a-z][a-z0-9]*\*?)( ?)")
LABEL = re.compile(r"(0|[1-9][0-9]*)([a-z]?)(?:-(0|[1-9][0-9]*)([a-z]?))?")
LINE = re.compile(rb"[^\r\n]*(?:\r\n|\n|\Z)")
LAYOUT = {"p", "m", "mi", "q1", "q2", "q3", "li1", "pi1", "b", "nb"}
METADATA = {
    "ide",
    "h",
    "toc1",
    "toc2",
    "toc3",
    "mt1",
    "mt2",
    "mt3",
    "ip",
    "is1",
    "ili",
    "d",
    "sp",
    "ms1",
    "s1",
    "cl",
    "pc",
}
CHARACTER = {"w", "+w", "+wh", "wj", "bk", "+bk", "qs"}
NOTES = {"f": {"fr", "ft", "fqa", "fl", "fq"}, "x": {"xo", "xt"}}


@dataclass(frozen=True)
class Unit:
    locator: str
    native_book: str
    book: str
    chapter: str
    label: str
    first: int
    first_segment: str
    last: int
    last_segment: str
    position: int
    offset: int
    end: int
    wording: str


@dataclass(frozen=True)
class StructuralUnit:
    locator: str
    native_book: str
    book: str
    chapter: str
    kind: str
    marker: str
    offset: int
    end: int
    wording: str


@dataclass(frozen=True)
class Book:
    member: str
    position: int
    canon_position: int
    sha256: str
    chapters: tuple[str, ...]
    units: tuple[Unit, ...]
    structural: tuple[StructuralUnit, ...] = ()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_archive(path: Path, expected: str) -> dict[str, bytes]:
    with path.open("rb") as stream:
        raw = stream.read(MAX_ARCHIVE + 1)
    if len(raw) > MAX_ARCHIVE or digest(raw) != expected:
        raise ValueError("archive size or digest mismatch")
    with ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        if len(members) > 100 or sum(m.file_size for m in members) > MAX_TOTAL:
            raise ValueError("archive inventory exceeds bounds")
        output: dict[str, bytes] = {}
        names: set[str] = set()
        for member in members:
            name = member.orig_filename
            if (
                not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name)
                or name.casefold() in names
                or name != member.filename
                or stat.S_IFMT(member.external_attr >> 16) not in (0, stat.S_IFREG)
                or member.flag_bits & 1
                or member.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                or member.file_size > MAX_MEMBER
            ):
                raise ValueError("unsafe or duplicate ZIP member")
            names.add(name.casefold())
            with archive.open(member) as stream:
                data = stream.read(member.file_size + 1)
            if len(data) != member.file_size:
                raise ValueError("ZIP member size mismatch")
            output[name] = data
    return output


def inline(payload: str) -> str:
    """Preserve display text through balanced inline markup."""
    pieces: list[str] = []
    stack: list[str] = []
    cursor = 0

    def append(fragment: str) -> None:
        if "\\" in fragment:
            raise ValueError("malformed inline marker")
        if stack and stack[-1] in {"w", "+w"}:
            fragment, sep, attrs = fragment.partition("|")
            if sep != "|" or not re.fullmatch(r'strong="[^"\\]+"', attrs):
                raise ValueError("unrecognized word attributes")
        if not stack or stack[0] not in NOTES:
            pieces.append(fragment)

    for marker in MARKER.finditer(payload):
        name, separator = marker.groups()
        append(payload[cursor : marker.start()])
        if name.endswith("*"):
            if not stack or stack.pop() != name[:-1]:
                raise ValueError("unbalanced inline marker")
            # Closing markers do not consume the following display space.
            cursor = marker.end() - len(separator)
        else:
            if not separator:
                raise ValueError("missing opening marker separator")
            if stack and name in NOTES.get(stack[0], set()):
                cursor = marker.end()
                continue
            if name not in CHARACTER and (name not in NOTES or stack):
                raise ValueError("unknown or misplaced inline marker: " + name)
            stack.append(name)
            cursor = marker.end()
    append(payload[cursor:])
    if stack:
        raise ValueError("unclosed inline marker")
    return "".join(pieces)


def parse_book(
    member: str,
    raw: bytes,
    native: str,
    position: int,
    canon_position: int,
) -> Book:
    chapters: list[str] = []
    units: list[Unit] = []
    structural: list[StructuralUnit] = []
    chunks: list[str] = []
    seen: set[tuple[str, str]] = set()
    label = ""
    start = end = 0

    def finish() -> None:
        if not label:
            return
        coords = LABEL.fullmatch(label)
        if coords is None or (chapters[-1], label) in seen:
            raise ValueError(f"{native}: invalid or duplicate verse label")
        first, a, last, b = coords.groups()
        lower, upper = (int(first), a), (int(last), b) if last else (int(first), a)
        if lower > upper:
            raise ValueError(f"{native}: inverted range")
        chapter = chapters[-1]
        seen.add((chapter, label))
        units.append(
            Unit(
                f"{native}.{chapter}.{label}",
                native,
                BOOK_ALIASES.get(native, native),
                chapter,
                label,
                *lower,
                *upper,
                len(units) + 1,
                start,
                end,
                "\n".join(chunks),
            )
        )
        chunks.clear()

    def add_structure(
        kind: str, marker: str, body: str, offset: int, stop: int
    ) -> None:
        wording = inline(body)
        if not chapters or not wording:
            raise ValueError(f"{member}: misplaced or empty structural text")
        structural.append(
            StructuralUnit(
                f"{native}.{chapters[-1]}.u{offset}",
                native,
                BOOK_ALIASES.get(native, native),
                chapters[-1],
                kind,
                marker,
                offset,
                stop,
                wording,
            )
        )

    for line in LINE.finditer(raw):
        if not line.group():
            continue
        data = line.group()
        encoding = "utf-8-sig" if line.start() == 0 else "utf-8"
        decoded = data.decode(encoding).removesuffix("\n").removesuffix("\r")
        if not decoded:
            continue
        marker, _, payload = decoded.rstrip(" ").partition(" ")
        if line.start() == 0:
            if marker != r"\id" or payload.split(" ")[0] != native:
                raise ValueError(f"{member}: source ID mismatch")
            continue
        if marker == r"\c":
            finish()
            label = ""
            if not re.fullmatch(r"[1-9][0-9]*", payload) or payload in chapters:
                raise ValueError(f"{member}: invalid chapter label")
            chapters.append(payload)
        elif marker == r"\v":
            finish()
            if not chapters:
                raise ValueError(f"{member}: verse outside a chapter")
            label, _, body = payload.partition(" ")
            if not LABEL.fullmatch(label):
                raise ValueError(f"{member}: invalid verse label")
            chunks.append(inline(body))
            start, end = line.span()
        elif marker.removeprefix("\\") in LAYOUT and marker.startswith("\\"):
            if payload:
                if (
                    not label
                    and native == "SIR"
                    and chapters[-1:] == ["51"]
                    and marker == r"\p"
                ):
                    add_structure("sirach-prayer-heading", "p", payload, *line.span())
                    continue
                if not label or marker in {r"\b", r"\nb"}:
                    raise ValueError(f"{member}: unexpected paragraph text")
                chunks.append(inline(payload))
                end = line.end()
        elif marker == r"\d" and native == "PSA":
            kind = (
                "psalm-acrostic-title"
                if chapters[-1:] == ["119"]
                else "psalm-superscription"
            )
            add_structure(kind, "d", payload, *line.span())
        elif marker.startswith("\\") and marker[1:] in METADATA:
            inline(payload)
        else:
            raise ValueError(f"{member}: unknown line marker {marker!r}")
    finish()
    if not units or set(chapters) != {unit.chapter for unit in units}:
        raise ValueError(f"{member}: empty Scripture chapter")
    return Book(
        member,
        position,
        canon_position,
        digest(raw),
        tuple(chapters),
        tuple(units),
        tuple(structural),
    )


def parse(path: Path) -> tuple[list[Book], dict[str, dict[str, int | str]]]:
    members = read_archive(path, DIGEST)
    catalogue = load_books(Path(__file__).with_name("books.tsv").read_bytes())
    canonical = {book["id"]: book["position"] for book in catalogue}
    books: list[Book] = []
    inventory: dict[str, dict[str, int | str]] = {}
    seen: set[str] = set()
    for member, raw in sorted(members.items()):
        inventory[member] = {"size": len(raw), "sha256": digest(raw)}
        match = FILE.fullmatch(member)
        if member in AUXILIARY or (match and match[1] == "FRT"):
            continue
        if match is None:
            raise ValueError("unknown archive member")
        native = match[1]
        book = BOOK_ALIASES.get(native, native)
        if native in BOOK_ALIASES.values() or book not in canonical or book in seen:
            raise ValueError("unknown, duplicate or unexpanded canon member")
        seen.add(book)
        books.append(parse_book(member, raw, native, len(books) + 1, canonical[book]))
    if seen != canonical.keys():
        raise ValueError("incomplete canon")
    return books, inventory
