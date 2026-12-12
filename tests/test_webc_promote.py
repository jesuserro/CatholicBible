# SPDX-License-Identifier: Apache-2.0
import gzip
import json
import tomllib
from pathlib import Path
from typing import cast
from zipfile import ZipFile

import pytest

from sacra73 import webc_candidate, webc_promote
from sacra73.webc import Book, digest, parse_book

ROOT = Path(__file__).resolve().parents[1]


def registry() -> dict[str, object]:
    return cast(
        dict[str, object],
        tomllib.loads((ROOT / "docs/sources.toml").read_text("utf-8")),
    )


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"archive_sha256": "wrong"},
        {"structural_sha256": "wrong"},
        {"dataset_version": "wrong"},
        {"text_terms": "CC0-1.0"},
        {"metadata_terms": ""},
        {"formats": ["CSV"]},
        {"packaging": ["gzip"]},
    ],
)
def test_default_deny(change: dict[str, object]) -> None:
    config = registry()
    config["webc_approval"] = [{**webc_promote.APPROVAL, **change}] if change else []
    with pytest.raises(PermissionError):
        webc_promote.require_approval(config)


def test_duplicate_approval_denied() -> None:
    with pytest.raises(PermissionError):
        webc_promote.require_approval(
            {
                **registry(),
                "webc_approval": [webc_promote.APPROVAL, webc_promote.APPROVAL],
            }
        )


@pytest.fixture
def candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path, list[Book], str]:
    def isolated_directory(path: Path) -> None:
        path.mkdir(mode=0o700)

    monkeypatch.setattr(webc_candidate, "private_directory", isolated_directory)
    monkeypatch.setattr(webc_promote, "private_directory", isolated_directory)
    book = parse_book(
        "example.usfm", b"\\id GEN fixture\n\\c 1\n\\v 1 Example.\n", "GEN", 1, 1
    )
    monkeypatch.setattr(
        webc_promote,
        "STRUCTURAL_SHA256",
        webc_promote.snapshot_digest((webc_promote.structural_records([book]),)),
    )
    src, dest = tmp_path / "candidate", tmp_path / "upload"
    webc_candidate.build_candidate(
        src,
        [book],
        lambda form: b"PGDMP synthetic" if form == "custom" else b"SELECT 1;\n",
    )
    return src, dest, [book], digest((src / "manifest.json").read_bytes())


@pytest.mark.parametrize(
    "kind", ["changed", "extra", "symlink", "missing", "metadata", "digest"]
)
def test_candidate_rejected(
    candidate: tuple[Path, Path, list[Book], str],
    kind: str,
) -> None:
    src, dest, books, candidate_digest = candidate
    match kind:
        case "changed":
            (src / "webc.dump").write_bytes(b"PGDMP changed")
        case "extra":
            (src / "legacy.md").touch()
        case "symlink":
            (src / "webc.txt").unlink()
            (src / "webc.txt").symlink_to(src / "webc.csv")
        case "missing":
            (src / "NOTICE.txt.gz").unlink()
        case "metadata":
            m = src / "manifest.json"
            metadata = json.loads(m.read_bytes())
            metadata["coverage"]["units"] = 9999
            m.write_text(json.dumps(metadata), encoding="utf-8")
            candidate_digest = digest(m.read_bytes())
        case "digest":
            candidate_digest = "0" * 64
        case _:
            pytest.fail(f"unknown fixture case: {kind}")
    with pytest.raises(ValueError):
        webc_promote.stage(src, candidate_digest, dest, books, registry())
    assert not dest.exists()


def test_exact_approval_packages_only_downloads(
    candidate: tuple[Path, Path, list[Book], str],
) -> None:
    src, dest, books, candidate_digest = candidate
    with pytest.raises(PermissionError):
        webc_promote.stage(src, candidate_digest, dest, books, {})
    assert not dest.exists()
    webc_promote.stage(src, candidate_digest, dest, books, registry())
    again = dest.with_name("again")
    webc_promote.stage(src, candidate_digest, again, books, registry())
    names = set(webc_promote.DOWNLOADS.values()) | {
        "manifest.json",
        "NOTICE.txt",
        "CC0-1.0.txt",
        "SHA256SUMS",
    }
    assert {file.name for file in dest.iterdir()} == names
    for name in names:
        assert (dest / name).read_bytes() == (again / name).read_bytes()
    manifest = json.loads((dest / "manifest.json").read_bytes())
    assert manifest["publication_status"] == "approved-for-distribution"
    assert manifest["candidate_manifest_sha256"] == candidate_digest
    assert manifest["rights"]["SQL"]["text_terms"] == "Public Domain"
    assert manifest["rights"]["SQL"]["metadata_terms"] == "CC0-1.0"
    assert (
        gzip.decompress((dest / "webc.txt.gz").read_bytes())
        == (src / "webc.txt").read_bytes()
    )
    assert (dest / "SHA256SUMS").read_text().splitlines() == [
        f"{digest((dest / name).read_bytes())}  {name}"
        for name in sorted(names - {"SHA256SUMS"})
    ]
    with ZipFile(dest / "webc-markdown.zip") as zipped:
        assert set(zipped.namelist()) == {
            "markdown/GEN.md",
            "NOTICE.txt",
            "CC0-1.0.txt",
            "metadata.json",
        }
        assert zipped.read("markdown/GEN.md") == (src / "markdown/GEN.md").read_bytes()
