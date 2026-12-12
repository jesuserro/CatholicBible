# SPDX-License-Identifier: Apache-2.0
"""Independently compare the publisher's USFX and USFM for shared native books."""

import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from sacra73.webc import DIGEST, METADATA, USFX_DIGEST, Book, read_archive

STRUCTURAL_COUNTS = {
    "psalm-superscription": 116,
    "psalm-acrostic-title": 22,
    "sirach-prayer-heading": 1,
}


def usfx_units(book: ET.Element) -> dict[tuple[str, str], str]:
    result: dict[tuple[str, str], str] = {}
    chapter = ""
    label = ""
    text: list[str] = []

    def add(fragment: str | None) -> None:
        if label and fragment is not None:
            text.append(fragment)

    def visit(element: ET.Element) -> None:
        nonlocal chapter, label
        match element.tag:
            case "v":
                if label or not chapter:
                    raise ValueError(
                        f"unexpected USFX verse start {book.attrib} {chapter} {label}"
                    )
                label = element.attrib["id"]
            case "ve":
                key = (chapter, label)
                if not label or key in result:
                    raise ValueError("unexpected USFX verse end")
                result[key] = "".join(text)
                text.clear()
                label = ""
            case "c":
                if label:
                    raise ValueError("unclosed USFX verse")
                chapter = element.attrib["id"]
            case "f" | "x" | "d" | "s" | "cl":
                for end in element.findall("ve"):
                    visit(end)
                return
            case "p" | "q" | "b":
                add(" ")
                if element.get("sfm") not in (
                    None,
                    "p",
                    "m",
                    "mi",
                    "q",
                    "li",
                    "pi",
                    "nb",
                ):
                    if any(child.tag == "v" for child in element.iter()):
                        raise ValueError("verse in USFX auxiliary element")
                    for end in element.findall("ve"):
                        visit(end)
                    return
            case "book" | "w" | "wj" | "qs" | "bk":
                pass
            case _:
                if label:
                    raise ValueError("unknown USFX in-verse element: " + element.tag)
                return
        add(element.text)
        for child in element:
            visit(child)
            add(child.tail)

    visit(book)
    if label:
        raise ValueError("unclosed USFX verse")
    return result


def compare_usfx(path: Path, books: list[Book]) -> dict[str, int]:
    xml = read_archive(path, USFX_DIGEST)["eng-web-c_usfx.xml"]
    if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
        raise ValueError("unexpected USFX declarations")
    root = ET.fromstring(xml)
    candidates = root.findall("book")
    by_id = {b.attrib["id"]: b for b in candidates}
    if root.tag != "usfx" or len(by_id) != len(candidates):
        raise ValueError("invalid USFX inventory")

    counts = {
        "matched": 0,
        "wording_differences": 0,
        "coordinate_differences": 0,
        "structural_matched": 0,
    }
    for book in books:
        native = book.units[0].native_book
        counterpart = usfx_units(by_id[native])
        expected_structure = usfx_structure(by_id[native], native)
        actual_structure = [
            (
                u.chapter,
                u.marker,
                sum(v.chapter == u.chapter and v.offset < u.offset for v in book.units),
                u.wording,
            )
            for u in book.structural
        ]
        if actual_structure != expected_structure:
            raise ValueError(
                f"{native}: structural wording, placement or coordinates differ"
            )
        counts["structural_matched"] += len(actual_structure)
        actual = {(u.chapter, u.label): u.wording for u in book.units}
        common = counterpart.keys() & actual.keys()
        counts["matched"] += len(common)
        counts["coordinate_differences"] += len(counterpart.keys() ^ actual.keys())
        counts["wording_differences"] += sum(
            counterpart[key].split() != actual[key].split() for key in common
        )
    return counts


def usfx_structure(book: ET.Element, native: str) -> list[tuple[str, str, int, str]]:
    """Walk publisher paragraph order, using preceding numbered units as anchors."""
    chapter = ""
    verses = 0
    units: list[tuple[str, str, int, str]] = []
    for element in book:
        if element.tag == "c":
            chapter = element.attrib["id"]
            verses = 0
        marker = ""
        if native == "PSA" and element.tag == "d":
            marker = "d"
        if (
            native == "SIR"
            and chapter == "51"
            and verses == 0
            and element.tag == "p"
            and element.text is not None
            and element.text.strip()
            and element.find(".//v") is None
        ):
            marker = "p"
        if marker:
            parts = [element.text or ""]
            for child in element:
                if child.tag in {"w", "wj", "bk"}:
                    parts.extend(child.itertext())
                elif child.tag not in {"ve", "f", "x"}:
                    raise ValueError(
                        f"unreviewed USFX {native} structural element: {child.tag}"
                    )
                parts.append(child.tail or "")
            units.append((chapter, marker, verses, "".join(parts).rstrip(" \r\n")))
        verses += sum(1 for _ in element.iter("v"))
    return units


def verify_source(path: Path, books: list[Book]) -> dict[str, int]:
    members = read_archive(path, DIGEST)
    private: Counter[str] = Counter()
    for book in books:
        raw = members[book.member]
        verses = list(re.finditer(rb"(?m)^\\v ([^ \r\n]+)", raw))
        chapters = re.findall(rb"(?m)^\\c ([^ \r\n]+)", raw)
        if tuple(ch.decode() for ch in chapters) != book.chapters:
            raise ValueError(f"{book.member}: chapter inventory mismatch")
        if len(verses) != len(book.units):
            raise ValueError(f"{book.member}: verse inventory mismatch")
        for idx, (match, unit) in enumerate(zip(verses, book.units, strict=True)):
            limit = verses[idx + 1].start() if idx + 1 < len(verses) else len(raw)
            if (
                match.start() != unit.offset
                or match[1].decode() != unit.label
                or not unit.offset < unit.end <= limit
                or (unit.end != len(raw) and raw[unit.end - 1 : unit.end] != b"\n")
            ):
                raise ValueError(f"{book.member}: verse byte offsets mismatch")

        native = book.units[0].native_book
        for match in re.finditer(rb"(?m)^\\([a-z0-9]+) ([^\r\n]+)", raw):
            marker = match[1].decode()
            if (
                marker in METADATA
                and match[2].strip()
                and not (native == "PSA" and marker == "d")
            ):
                private[marker] += 1
        for unit in book.structural:
            line = raw[unit.offset : unit.end]
            if not line.startswith(
                f"\\{unit.marker} ".encode()
            ) or b"\n" in line.rstrip(b"\r\n"):
                raise ValueError(f"{book.member}: structural offset mismatch")
    if Counter(u.kind for book in books for u in book.structural) != STRUCTURAL_COUNTS:
        raise ValueError("unnumbered source text inventory differs")
    if sum(u.marker == "d" for book in books for u in book.structural) != 138:
        raise ValueError("Psalm descriptive marker count differs")
    return dict(sorted(private.items()))
