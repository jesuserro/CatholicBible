# SPDX-License-Identifier: Apache-2.0
"""Independently compare the publisher's USFX and USFM for shared native books."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from sacra73.webc import DIGEST, USFX_DIGEST, Book, read_archive

NON_NUMBERED = {"psalm_superscriptions": 138, "sirach_51_prayer_heading": 1}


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

    counts = {"matched": 0, "wording_differences": 0, "coordinate_differences": 0}
    for book in books:
        native = book.units[0].native_book
        counterpart = usfx_units(by_id[native])
        actual = {(u.chapter, u.label): u.wording for u in book.units}
        common = counterpart.keys() & actual.keys()
        counts["matched"] += len(common)
        counts["coordinate_differences"] += len(counterpart.keys() ^ actual.keys())
        counts["wording_differences"] += sum(
            counterpart[key].split() != actual[key].split() for key in common
        )
    return counts


def verify_source(path: Path, books: list[Book]) -> None:
    members = read_archive(path, DIGEST)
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

    psalms = next(members[b.member] for b in books if b.units[0].native_book == "PSA")
    sirach = next(members[b.member] for b in books if b.units[0].native_book == "SIR")
    prayer = re.search(rb"(?m)^\\c 51 +\n(.*?)^\\v 1 ", sirach, re.DOTALL)
    if {
        "psalm_superscriptions": len(re.findall(rb"(?m)^\\d ", psalms)),
        "sirach_51_prayer_heading": (
            len(re.findall(rb"(?m)^\\p [^ \r\n]", prayer[1])) if prayer else 0
        ),
    } != NON_NUMBERED:
        raise ValueError("unnumbered source text inventory differs")
