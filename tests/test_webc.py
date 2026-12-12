# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
from zipfile import ZipFile

import pytest

from sacra73.webc import DIGEST, digest, parse_book, read_archive

SYNTHETIC = (
    "\ufeff\\id ESG synthetic\r\n\\c 1  \r\n"
    "\\v 0 Élan.\r\n"
    '\\v 1-2 \\wj A \\w café|strong="TEST"\\w* \\wj*—quoted.'
    "\\f + \\fr 1:1 \\ft hidden\\f*  \r\n"
    "\\q2 A second line.\r\n"
    "\\d An unnumbered title.\r\n"
    "\\v 3a First.\\x + \\xo 1:3 \\xt excluded\\x*\r\n"
    "\\v 3b Second.\r\n"
    "\\v 5 \\f + \\ft An empty unit.\\f*\r\n"
).encode()


def test_source_native_structure() -> None:
    book = parse_book("sample.usfm", SYNTHETIC, "ESG", 4, 17)
    assert (book.position, book.canon_position, book.chapters) == (4, 17, ("1",))
    zero, bridge, first, second, empty = book.units
    assert (zero.book, zero.locator, zero.wording) == ("EST", "ESG.1.0", "Élan.")
    assert (bridge.label, bridge.first, bridge.last) == ("1-2", 1, 2)
    assert bridge.wording == "A café —quoted.\nA second line."
    assert SYNTHETIC[bridge.offset : bridge.end].endswith(b"\\q2 A second line.\r\n")
    assert (first.label, first.first_segment, first.wording) == ("3a", "a", "First.")
    assert (second.label, second.first_segment, second.wording) == (
        "3b",
        "b",
        "Second.",
    )
    assert empty.label == "5" and empty.wording == ""


@pytest.mark.parametrize(
    "line", [r"\zzz invalid", r"\v 10 \wj unclosed", r"\v 9-8 inverted"]
)
def test_parse_rejects_unknown_and_ambiguous_input(line: str) -> None:
    with pytest.raises(ValueError):
        parse_book("sample.usfm", SYNTHETIC + (line + "\n").encode(), "ESG", 1, 1)


@pytest.mark.parametrize("members", [("../source",), ("sample", "SAMPLE"), (r"x\x",)])
def test_zip_rejects_unsafe_members(tmp_path: Path, members: tuple[str, ...]) -> None:
    path = tmp_path / "source.zip"
    with ZipFile(path, "w") as archive:
        for member in members:
            archive.writestr(member, b"fixture")
    with pytest.raises(ValueError, match="ZIP member"):
        read_archive(path, digest(path.read_bytes()))


def test_zip_rejects_wrong_digest(tmp_path: Path) -> None:
    path = tmp_path / "source.zip"
    path.write_bytes(b"fixture")
    with pytest.raises(ValueError, match="digest"):
        read_archive(path, DIGEST)


def test_structural_text_keeps_its_own_marker_and_position() -> None:
    raw = (
        b"\\id PSA fixture\n\\c 119\n\\d First title.\n"
        b"\\v 1 first numbered unit.\n\\d Second title.\n\\v 2 second numbered unit.\n"
        b"\\sp private speaker label\n"
    )
    book = parse_book("sample.usfm", raw, "PSA", 1, 1)
    first, second = book.structural
    assert (first.kind, first.marker, first.chapter) == (
        "psalm-acrostic-title",
        "d",
        "119",
    )
    assert first.locator != book.units[0].locator
    assert raw[first.offset : first.end] == b"\\d First title.\n"
    assert first.offset < book.units[0].offset < second.offset < book.units[1].offset
    assert [unit.label for unit in book.units] == ["1", "2"]

    sirach = parse_book(
        "sirach.usfm",
        b"\\id SIR fixture\n\\c 51\n\\p Prayer title.\n\\v 1 Numbered wording.\n",
        "SIR",
        1,
        1,
    )
    (title,) = sirach.structural
    assert (title.kind, title.marker, title.wording) == (
        "sirach-prayer-heading",
        "p",
        "Prayer title.",
    )
    assert title.offset < sirach.units[0].offset
