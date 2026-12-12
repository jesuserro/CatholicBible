# SPDX-License-Identifier: Apache-2.0
"""Verify a WEBC candidate and stage its approved downloads privately."""

import argparse
import gzip
import io
import re
import stat
import tomllib
from datetime import date
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from sacra73.catalogue import json_bytes
from sacra73.webc import DIGEST, REVISION, RIGHTS_URL, SOURCE, Book, digest, parse
from sacra73.webc_candidate import (
    DATASET,
    FORMATS,
    METADATA_SCOPE,
    NOTICE,
    SCOPE,
    TERMS,
    candidate_manifest,
    private_directory,
)
from sacra73.webc_load import STRUCTURAL_SHA256, snapshot_digest, structural_records

ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS = {
    "Markdown": "webc-markdown.zip",
    "TXT": "webc.txt.gz",
    "CSV": "webc.csv.gz",
    "JSON": "webc.json.gz",
    "JSONL": "webc.jsonl.gz",
    "SQL": "webc.sql.gz",
    "PostgreSQL custom": "webc.dump",
}
METADATA_TERMS = "CC0-1.0"
APPROVAL: dict[str, object] = {
    "source": SOURCE,
    "revision": REVISION,
    "archive_sha256": DIGEST,
    "dataset_version": DATASET,
    "reviewer": "Sacra73 Director",
    "decided_on": date(2026, 12, 12),
    "ingestion": True,
    "text_terms": TERMS,
    "text_scope": SCOPE,
    "structural_sha256": STRUCTURAL_SHA256,
    "metadata_terms": METADATA_TERMS,
    "metadata_scope": METADATA_SCOPE,
    "formats": list(FORMATS),
    "packaging": ["gzip", "zip"],
    "publisher_terms": RIGHTS_URL,
    "bundled_terms": "copr.htm",
}


def require_approval(registry: dict[str, object]) -> dict[str, object]:
    """Require one exact, scoped approval."""
    policy = {
        "default": "deny",
        "require": [
            "pinned_provenance",
            "verified_permission",
            "reviewed_scope",
            "required_notices",
        ],
    }
    if (
        registry.get("public_export") != policy
        or registry.get("schema_version") != 1
        or registry.get("webc_approval") != [APPROVAL]
        or date.today() < date(2026, 12, 12)
    ):
        raise PermissionError("missing, altered or conflicting WEBC approval")
    return {**APPROVAL, "decided_on": "2026-12-12"}


def read_files(root: Path, expected: set[str]) -> dict[str, bytes]:
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError("candidate must be a real directory")
    actual: dict[str, bytes] = {}
    total = 0
    directories = {Path(key).parent.as_posix() for key in expected} - {"."}
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode) and relative in directories:
            continue
        if (
            relative not in expected
            or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_size > 32_000_000
        ):
            raise ValueError(f"unexpected or unsafe candidate entry: {relative}")
        with path.open("rb") as stream:
            data = stream.read(info.st_size + 1)
        total += len(data)
        if len(data) != info.st_size or total > 100_000_000:
            raise ValueError(f"candidate size differs or exceeds bounds: {relative}")
        actual[relative] = data
    if actual.keys() != expected:
        raise ValueError("candidate file set is incomplete")
    return actual


def verified_candidate(
    root: Path,
    manifest_sha256: str,
    books: list[Book],
) -> tuple[dict[str, bytes], dict[str, object]]:
    markdown = {f"markdown/{book.units[0].native_book}.md" for book in books}
    paths = markdown | {"NOTICE.txt", "webc.dump"}
    paths.update(
        name.removesuffix(".gz") for name in DOWNLOADS.values() if name.endswith(".gz")
    )
    gzip_paths = paths - {"webc.dump"}
    files = read_files(
        root, paths | {f"{key}.gz" for key in gzip_paths} | {"manifest.json"}
    )
    if (
        not re.fullmatch(r"[a-f0-9]{64}", manifest_sha256)
        or digest(files["manifest.json"]) != manifest_sha256
    ):
        raise ValueError("candidate manifest digest differs from the verified digest")

    artifacts: dict[str, dict[str, str | int]] = {}
    for key in paths:
        data = files[key]
        artifacts[key] = {"bytes": len(data), "sha256": digest(data)}
        if key in gzip_paths:
            compressed = files[f"{key}.gz"]
            if compressed != gzip.compress(data, compresslevel=6, mtime=0):
                raise ValueError(f"candidate gzip differs: {key}")
            artifacts[key].update(
                gzip_bytes=len(compressed), gzip_sha256=digest(compressed)
            )

    manifest = candidate_manifest(books, artifacts)
    if files["manifest.json"] != json_bytes(manifest):
        raise ValueError("candidate content, coverage, provenance or metadata differs")
    if files["NOTICE.txt"] != (NOTICE + "\n").encode() or not files[
        "webc.dump"
    ].startswith(b"PGDMP"):
        raise ValueError("candidate notice or PostgreSQL dump differs")
    return files, manifest


def markdown_zip(files: dict[str, bytes], metadata: dict[str, object]) -> bytes:
    entries = {
        name: data
        for name, data in files.items()
        if re.fullmatch(r"markdown/[A-Z0-9]{3}\.md", name)
    }
    entries.update(
        {
            "NOTICE.txt": files["NOTICE.txt"],
            "CC0-1.0.txt": files["CC0-1.0.txt"],
            "metadata.json": json_bytes(metadata),
        }
    )
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, date_time=(2026, 12, 12, 0, 0, 0))
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    return buffer.getvalue()


def stage(
    candidate: Path,
    manifest_sha256: str,
    out: Path,
    books: list[Book],
    registry: dict[str, object],
) -> None:
    approval = require_approval(registry)
    if snapshot_digest((structural_records(books),)) != STRUCTURAL_SHA256:
        raise ValueError("unapproved structural text snapshot")
    files, metadata = verified_candidate(candidate, manifest_sha256, books)
    del metadata["artifacts"]
    metadata.update(
        publication_status="approved-for-distribution",
        coverage_scope=(
            "All 73 books, 35,408 numbered source units, 138 Psalm d titles, "
            "and the Sirach 51 unnumbered prayer heading."
        ),
        candidate_manifest_sha256=manifest_sha256,
        publisher_notice=NOTICE,
        rights={
            form: {**approval, "format": form, "download": name}
            for form, name in DOWNLOADS.items()
        },
    )
    cc0 = (ROOT / "LICENSES/CC0-1.0.txt").read_bytes()
    if (
        digest(cc0)
        != "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499"
    ):
        raise ValueError("CC0 license bytes differ")
    files["CC0-1.0.txt"] = cc0
    files["NOTICE.txt"] += (
        b"\nSacra73's factual book mappings and coverage and artifact metadata are "
        b"dedicated under CC0-1.0. This dedication applies to Sacra73-authored "
        b"metadata only.\n"
    )
    assets = {
        name: files[name] for name in DOWNLOADS.values() if name != "webc-markdown.zip"
    }
    assets["webc-markdown.zip"] = markdown_zip(
        files,
        {
            **{
                key: value
                for key, value in metadata.items()
                if key != "candidate_manifest_sha256"
            },
            "rights": {"Markdown": approval},
            "format": "Markdown",
        },
    )
    assets.update({"NOTICE.txt": files["NOTICE.txt"], "CC0-1.0.txt": cc0})
    metadata["artifacts"] = {
        name: {"bytes": len(data), "sha256": digest(data)}
        for name, data in assets.items()
    }
    assets["manifest.json"] = json_bytes(metadata)
    assets["SHA256SUMS"] = "".join(
        f"{digest(data)}  {name}\n" for name, data in sorted(assets.items())
    ).encode()
    private_directory(out)
    for name, data in assets.items():
        path = out / name
        path.write_bytes(data)
        path.chmod(0o400)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument(
        "manifest_sha256", help="SHA-256 recorded by the isolated smoke"
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    private_root = ROOT / ".webc"
    if private_root.is_symlink() or args.candidate.parent.resolve() != private_root:
        raise ValueError(
            "the candidate must be directly under the private .webc directory"
        )
    books, _ = parse(private_root / f"{DIGEST}.zip")
    registry = tomllib.loads((ROOT / "docs/sources.toml").read_text("utf-8"))
    stage(args.candidate, args.manifest_sha256, args.output, books, registry)


if __name__ == "__main__":
    main()
