# SPDX-License-Identifier: Apache-2.0
import csv
import hashlib
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from sacra73 import catalogue
from sacra73.audit import audit, inspect_file, reference_issue

ROOT = catalogue.ROOT


@pytest.mark.parametrize(
    ("locator", "issue"),
    [
        ("Gn 1-50", None),
        ("Gn 1,1-2,4a", None),
        ("Gn 2,4b-7", None),
        ("Gn 2,4b-4", None),
        ("Gn 2,4b-4a", "descending-range"),
        ("Jn 17, 1-26", "noncompact-reference"),
        ("Gn 1,1-3.2,1-4", None),
        ("Gn 1,1-2,1-8", "unsupported-reference-syntax"),
        ("Gn 1:4-2", "descending-range"),
        ("Gn 2:1-1:12", "descending-range"),
        ("Gn 1:0", "nonpositive-coordinate"),
        ("Gn 1:1 2", "unsupported-reference-syntax"),
        ("Jn 99:99", None),
        ("Other 1:2", "unsupported-reference-syntax"),
    ],
)
def test_reference_classification(locator: str, issue: str | None) -> None:
    assert reference_issue(locator) == issue


def test_numbering_uses_parent_and_distinguishes_editorial_labels() -> None:
    report = inspect_file(
        "en/Gn/index.md",
        b"# Test\n1. I. PRIVATE TEXT\n\t1. Nested\n\t3. Gap\n2. Parent\n"
        b"\t1. Fresh group\n\t\t\t1. Skips parent\n 1. Spaces\n3) Alternate\n",
        set(),
        {},
        {},
    )
    assert report["ordered_list_depths"] == {0: 2, 1: 3, 3: 1}
    assert report["finding_counts"] == {
        "double-prefix": 1,
        "sibling-sequence": 1,
        "indentation-candidate": 2,
        "numbering-candidate": 1,
        "missing-locator": 8,
    }
    assert b"PRIVATE TEXT" not in catalogue.json_bytes(report)


def test_audit_baseline() -> None:
    report = audit()
    assert report["file_count"] == 10
    assert report["duplicate_files"] == [["en/index.md", "es/index.md"]]
    encoded = catalogue.json_bytes(report)
    assert encoded == catalogue.json_bytes(audit())
    files = {file["path"]: file for file in json.loads(encoded)["files"]}
    for language in ("en", "es"):
        index = files[f"{language}/index.md"]
        assert index["finding_counts"]["double-prefix"] == 373
        assert index["finding_counts"]["missing-locator"] == 3608
        assert index["counts"]["explicit_references"] == 126
        assert index["canonical_coverage"] == {"OT": 46, "NT": 27, "missing_ids": []}
        assert [
            f["line"]
            for f in index["findings"]
            if f["classification"] == "sibling-sequence"
        ] == [1565, 1579, 1615, 1658, 2814, 3160]
    spanish = files["es/books.md"]
    assert spanish["counts"]["wiki_list_lines"] == 73
    assert spanish["counts"]["wiki_targets"] == 75
    assert spanish["finding_counts"]["missing-wiki-destination"] == 75
    assert files["en/books.md"]["canonical_coverage"]["OT"] == 39


def test_canon_rejects_duplicate_and_incomplete_rows() -> None:
    rows = (ROOT / "src/sacra73/books.tsv").read_bytes().splitlines(keepends=True)
    with pytest.raises(ValueError, match="duplicate book ID"):
        catalogue.load_books(b"".join([*rows[:-1], rows[-2]]))
    with pytest.raises(ValueError, match="incomplete canon"):
        catalogue.load_books(b"".join(rows[:-1]))
    with pytest.raises(ValueError, match="unexpected book ID"):
        catalogue.load_books(b"".join([b"ZZZ\tUnknown\tDesconocido\n", *rows[1:]]))


@pytest.fixture
def export_checkout(tmp_path: Path) -> Path:
    # Stage only the exact authored runtime inputs. This also works before commit.
    for name in (
        "src/sacra73/__init__.py",
        "src/sacra73/catalogue.py",
        "src/sacra73/books.tsv",
        "docs/catalogue-sources.toml",
        "LICENSES/CC0-1.0.txt",
        "pyproject.toml",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / name).read_bytes())
    return tmp_path


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        (
            'allow = ["sacra73-book-metadata"]',
            'allow = ["legacy-navarra-index"]',
            "allowlist",
        ),
        ('allow = ["sacra73-book-metadata"]', "allow = []", "allowlist"),
        ('status = "approved"', 'status = "pending"', "unapproved"),
        ('date = "2026-12-09"', "", "unapproved"),
        (
            'scope = "Sacra73-authored basic factual book metadata only"',
            'scope = "all sources"',
            "unapproved",
        ),
        ('formats = ["CSV", "JSON"]', 'formats = ["CSV", "JSON", "Markdown"]', "scope"),
        ('revision = "0.1.0"', 'revision = "0.2.0"', "unapproved"),
        ("[sources.ccc-en]", "[sources.unknown]", "unexpected or missing"),
    ],
)
def test_export_denies_unapproved_sources(
    export_checkout: Path,
    monkeypatch: pytest.MonkeyPatch,
    old: str,
    new: str,
    error: str,
) -> None:
    registry_path = export_checkout / "docs/catalogue-sources.toml"
    registry = registry_path.read_text("utf-8")
    assert old in registry
    registry_path.write_text(registry.replace(old, new), "utf-8")
    monkeypatch.setattr(catalogue, "ROOT", export_checkout)
    with pytest.raises(ValueError, match=error):
        catalogue.main()
    assert not (export_checkout / "dist").exists()


@pytest.mark.parametrize("repin_registry", [False, True])
def test_export_rejects_changed_bytes(
    export_checkout: Path, monkeypatch: pytest.MonkeyPatch, repin_registry: bool
) -> None:
    book_path = export_checkout / "src/sacra73/books.tsv"
    original = book_path.read_bytes()
    changed = original.replace(b"Genesis", b"Changed")
    book_path.write_bytes(changed)
    if repin_registry:
        registry = export_checkout / "docs/catalogue-sources.toml"
        registry.write_text(
            registry.read_text("utf-8").replace(
                hashlib.sha256(original).hexdigest(),
                hashlib.sha256(changed).hexdigest(),
            ),
            "utf-8",
        )
    monkeypatch.setattr(catalogue, "ROOT", export_checkout)
    with pytest.raises(
        ValueError, match=r"approved SHA-256|rights decision is unapproved"
    ):
        catalogue.main()
    assert not (export_checkout / "dist").exists()


def test_export_refuses_extra_files(
    export_checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = export_checkout / "dist/catalogue"
    directory.mkdir(parents=True)
    (directory / "unrelated.txt").write_text("extra", "utf-8")
    monkeypatch.setattr(catalogue, "ROOT", export_checkout)
    with pytest.raises(ValueError, match="unexpected catalogue output entry"):
        catalogue.main()
    assert sorted(path.name for path in directory.iterdir()) == ["unrelated.txt"]


def test_export_from_checkout_without_legacy(export_checkout: Path) -> None:
    archive = subprocess.check_output(["git", "archive", "HEAD"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        assert not any(
            name.split("/")[0] in {"en", "es", "dist"} for name in tar.getnames()
        )

    directory = export_checkout / "dist/catalogue"
    cmd = [sys.executable, "-m", "sacra73.catalogue"]
    subprocess.run(
        cmd,
        check=True,
        cwd=export_checkout,
        env={"PYTHONPATH": "src", "PYTHONHASHSEED": "1"},
    )
    files = {path.name: path.read_bytes() for path in directory.iterdir()}
    subprocess.run(
        cmd,
        check=True,
        cwd=export_checkout,
        env={"PYTHONPATH": "src", "PYTHONHASHSEED": "2"},
    )
    assert files == {path.name: path.read_bytes() for path in directory.iterdir()}
    assert set(files) == {
        "books.csv",
        "books.json",
        "manifest.json",
        "NOTICE.txt",
        "CC0-1.0.txt",
        "SHA256SUMS",
    }
    checksum_lines = files.pop("SHA256SUMS").decode().splitlines()
    assert checksum_lines == [
        f"{hashlib.sha256(content).hexdigest()}  {name}"
        for name, content in sorted(files.items())
    ]

    rows = json.loads(files["books.json"])
    assert len(rows) == 73
    assert [row["position"] for row in rows] == list(range(1, 74))
    assert {row["id"] for row in rows if row["testament"] == "OT"} == catalogue.OT
    assert {row["id"] for row in rows if row["testament"] == "NT"} == catalogue.NT
    assert list(csv.DictReader(io.StringIO(files["books.csv"].decode()))) == [
        {key: str(value) for key, value in row.items()} for row in rows
    ]
    assert all(set(row) == {"id", "en", "es", "testament", "position"} for row in rows)
    manifest = json.loads(files["manifest.json"])
    assert manifest["id_namespace"] == "sacra73"
    assert manifest["license"] == "CC0-1.0"
    assert manifest["approval"] == {
        "reviewer": "Sacra73 Director",
        "date": "2026-12-09",
        "scope": "Sacra73-authored basic factual book metadata only",
    }
    assert manifest["public_export"] == {
        "allow": ["sacra73-book-metadata"],
        "distribution": "public",
        "formats": ["CSV", "JSON"],
    }
    ids = {row["en"]: row["id"] for row in rows}
    assert ids["Esther"] == "EST"
    assert ids["Daniel"] == "DAN"
    assert not {"ESG", "DAG"} & set(ids.values())
    assert manifest["coverage"] == {"OT": 46, "NT": 27, "languages": ["en", "es"]}
    assert b"Approved by Sacra73 Director on 2026-12-09" in files["NOTICE.txt"]
