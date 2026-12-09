# SPDX-License-Identifier: Apache-2.0
import re
import sys
import tomllib
import unicodedata
from collections import Counter
from pathlib import Path
from typing import TypedDict

from sacra73.catalogue import NT, OT, ROOT, json_bytes, load_books, sha256

LIST = re.compile(r"([ \t]*)([0-9]{1,9})\.[ \t]+(\S.*)")
LIST_CANDIDATE = re.compile(r"[ \t]*[0-9]{1,9}[.)](?![0-9])")
HEADING = re.compile(r"(#{1,6})[ \t]+(.+)")
PREFIX = re.compile(r"(?:[IVXLCDM]+|[0-9]+)\.[ \t]+")
WIKI = re.compile(r"\[\[([^\[\]]+)\]\]")
REFERENCE = re.compile(r"\{([^{}]*)\}|\(((?:Gn|Jn)\s+[0-9][^()]*)\)")
POINT = r"[0-9]{1,3}"
VERSE = rf"{POINT}[a-z]?"
RANGE = re.compile(rf"({POINT})(?:[,:]({VERSE}))?(?:-({VERSE})(?:[,:]({VERSE}))?)?")
SPANISH_LIST_ALIASES = {"siracida": "SIR", "cantar de salomon": "SNG"}
ENGLISH_LIST_ALIASES = {"psalm": "PSA", "song of solomon": "SNG"}


class Finding(TypedDict):
    line: int
    classification: str
    reason: str


def normalized(text: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", text.casefold())
        if not unicodedata.combining(char)
    )


def index_name(text: str) -> str:
    name = normalized(re.split(r"\s*[({]", text, maxsplit=1)[0].strip())
    name = re.sub(
        r"^evangelio segun san |^carta (?:a (?:los )?|de (?:san )?)", "", name
    )
    for ordinal, number in (("primera", 1), ("segunda", 2), ("tercera", 3)):
        if name.startswith(ordinal + " carta "):
            name = re.sub(
                rf"^{ordinal} carta (?:a (?:los )?|de (?:san )?)", f"{number} ", name
            )
    return name


def reference_issue(ref: str) -> str | None:
    book, _, locator = ref.partition(" ")
    if book not in {"Gn", "Jn"} or not locator.strip():
        return "unsupported-reference-syntax"
    compact = re.sub(r"\s*([,:.\-])\s*", r"\1", locator.strip())
    ranges: list[re.Match[str]] = []
    for span in compact.split("."):
        match = RANGE.fullmatch(span)
        if match is None:
            return "unsupported-reference-syntax"
        ranges.append(match)
    for match in ranges:
        start, verse, end, end_verse = match.groups()
        if (verse is None and end_verse is not None) or (
            (verse is None or end_verse is not None) and end and end[-1].isalpha()
        ):
            return "unsupported-reference-syntax"

        def coordinate(value: str) -> tuple[int, str]:
            digits = value.rstrip("abcdefghijklmnopqrstuvwxyz")
            return int(digits), value[len(digits) :]

        if any(
            coordinate(value)[0] == 0 for value in match.groups() if value is not None
        ):
            return "nonpositive-coordinate"
        if end is None:
            continue
        if end_verse is not None:
            assert verse is not None
            if (int(start), coordinate(verse)) > (int(end), coordinate(end_verse)):
                return "descending-range"
        else:
            # Treat a bare range endpoint as the end of its verse.
            end_number, end_segment = coordinate(end)
            if coordinate(verse or start) > (end_number, end_segment or "{"):
                return "descending-range"
    if re.search(r"\s", locator):
        return "noncompact-reference"
    return None


def inspect_file(
    path: str,
    data: bytes,
    stems: set[str],
    names: dict[str, str],
    spanish: dict[str, str],
) -> dict[str, object]:
    lines = data.decode("utf-8").splitlines()
    general = path in {"en/index.md", "es/index.md"}
    mapping = "/Gn/" in path or path.endswith("/Jn-index.md")
    book_list = path.endswith("/books.md")
    findings: list[Finding] = []
    counts: Counter[str] = Counter()
    list_depths: Counter[int] = Counter()
    heading_levels: Counter[int] = Counter()
    list_siblings: list[int] = []
    heading_siblings: dict[int, int] = {}
    covered: set[str] = set()

    def flag(line: int, classification: str, reason: str) -> None:
        findings.append(
            Finding(line=line, classification=classification, reason=reason)
        )

    def cover(line: int, book_ids: set[str]) -> None:
        if len(book_ids) != 1:
            flag(
                line, "coverage-candidate", "unmapped or conflicting book label on line"
            )
        elif covered & book_ids:
            flag(line, "coverage-candidate", "book already mapped on an earlier line")
        else:
            covered.update(book_ids)

    for line_no, line in enumerate(lines, 1):
        ordered = LIST.fullmatch(line)
        heading = HEADING.fullmatch(line)
        if ordered:
            indent, outer, title = ordered.groups()
            depth = len(indent)
            if set(indent) - {"\t"}:
                flag(
                    line_no,
                    "indentation-candidate",
                    "ordered marker uses space indentation",
                )
                list_siblings.clear()
            else:
                list_depths[depth] += 1
                if depth > len(list_siblings):
                    flag(
                        line_no,
                        "indentation-candidate",
                        "ordered marker skips parent depth",
                    )
                    list_siblings.extend([0] * (depth - len(list_siblings)))
                expected = list_siblings[depth] + 1 if depth < len(list_siblings) else 1
                if int(outer) != expected:
                    flag(
                        line_no,
                        "sibling-sequence",
                        f"found {int(outer)}, expected {expected}",
                    )
                list_siblings[depth:] = [int(outer)]
            if PREFIX.match(title):
                flag(
                    line_no,
                    "double-prefix",
                    "ordered marker followed by editorial numeral",
                )
            if outer.startswith("0"):
                flag(line_no, "numbering-candidate", "ordered marker starts with zero")
            if general and depth == 0:
                book_id = spanish.get(index_name(title))
                cover(line_no, {book_id} if book_id is not None else set())
        elif LIST_CANDIDATE.match(line):
            flag(
                line_no,
                "numbering-candidate",
                "possible unsupported or malformed list marker",
            )
        elif "/Jn-1-" in path and re.match(r"[0-9]+[ \t]+", line):
            counts["plain_verse_labels"] += 1

        if heading:
            level = len(heading[1])
            heading_levels[level] += 1
            list_siblings.clear()
            for deeper in range(level + 1, 7):
                heading_siblings.pop(deeper, None)
            numeral = re.match(r"([0-9]+)\.\s", heading[2])
            if numeral:
                counts["numbered_headings"] += 1
                number = int(numeral[1])
                expected = heading_siblings.get(level, 0) + 1
                if level > 1 and number != expected:
                    flag(
                        line_no,
                        "heading-sequence",
                        f"found {number}, expected {expected}",
                    )
                heading_siblings[level] = number
            elif PREFIX.match(heading[2]):
                counts["roman_headings"] += 1

        refs = list(REFERENCE.finditer(line))
        counts["explicit_references"] += len(refs)
        for ref in refs:
            issue = reference_issue(ref[1] if ref[1] is not None else ref[2])
            if issue is not None:
                flag(line_no, issue, "restricted locator grammar check")
        remaining = REFERENCE.sub("", line)
        if any(marker in remaining for marker in ("{", "}")) or re.search(
            r"\((?:Gn|Jn)\s+[0-9]", remaining
        ):
            flag(
                line_no,
                "unsupported-reference-delimiter",
                "unmatched locator delimiter",
            )
        if ((general and ordered) or (mapping and (ordered or heading))) and not refs:
            flag(
                line_no,
                "missing-locator",
                "index entry has no recognized explicit locator",
            )

        links = WIKI.findall(line)
        counts["wiki_targets"] += len(links)
        if book_list and line.startswith("* [["):
            counts["wiki_list_lines"] += 1
            ids = [names.get(normalized(link.removeprefix("San "))) for link in links]
            cover(
                line_no,
                set()
                if None in ids
                else {book_id for book_id in ids if book_id is not None},
            )
        for link in links:
            if link not in stems:
                flag(
                    line_no,
                    "missing-wiki-destination",
                    "no exact Markdown stem in language tree",
                )

    result: dict[str, object] = {
        "path": path,
        "sha256": sha256(data),
        "lines": len(lines),
        "counts": dict(counts),
        "ordered_list_depths": dict(list_depths),
        "heading_levels": dict(heading_levels),
        "finding_counts": dict(
            Counter(finding["classification"] for finding in findings)
        ),
        "findings": findings,
    }
    if general or book_list:
        result["canonical_coverage"] = {
            "OT": len(covered & OT),
            "NT": len(covered & NT),
            "missing_ids": sorted((OT | NT) - covered),
        }
    return result


def audit() -> dict[str, object]:
    books = load_books(Path(__file__).with_name("books.tsv").read_bytes())
    # Resolve legacy names to Sacra73 IDs from the same catalogue used for export.
    spanish = {normalized(book["es"]): book["id"] for book in books}
    inventory = tomllib.loads((ROOT / "docs/sources.toml").read_text("utf-8"))
    paths = sorted(
        ROOT / path
        for source in inventory["sources"]
        if source["status"] == "historical"
        for path in source["paths"]
    )
    if len(set(paths)) != 10 or not all(path.is_file() for path in paths):
        raise ValueError(
            "the ten inventoried Markdown files require a repository checkout"
        )
    files: list[dict[str, object]] = []
    groups: dict[str, list[str]] = {}
    for language in ("en", "es"):
        local_paths = [path for path in paths if path.is_relative_to(ROOT / language)]
        stems = {p.stem for p in local_paths}
        if language == "en":
            names = {normalized(book["en"]): book["id"] for book in books}
            names.update(ENGLISH_LIST_ALIASES)
        else:
            names = spanish | SPANISH_LIST_ALIASES
        for path in local_paths:
            relative = path.relative_to(ROOT).as_posix()
            data = path.read_bytes()
            groups.setdefault(sha256(data), []).append(relative)
            files.append(inspect_file(relative, data, stems, names, spanish))

    duplicates = [group for group in groups.values() if len(group) > 1]
    return {
        "schema_version": 1,
        "file_count": len(files),
        "duplicate_files": duplicates,
        "language_review": [
            {
                "path": "en/index.md",
                "line": 1,
                "classification": "confirmed-language-path-mismatch",
                "reason": "Spanish by manual review; bytes match es/index.md",
            }
        ]
        if ["en/index.md", "es/index.md"] in duplicates
        else [],
        "files": files,
    }


if __name__ == "__main__":
    sys.stdout.buffer.write(json_bytes(audit()))
