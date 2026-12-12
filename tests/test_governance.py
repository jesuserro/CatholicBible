# SPDX-License-Identifier: Apache-2.0
import hashlib
import re
import subprocess
import tomllib
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = "64ff719f1c55946509ffba848a31f63514aea726"
LICENSE_DIGESTS = {
    "Apache-2.0": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "CC-BY-4.0": "9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411",
    "CC0-1.0": "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def test_legacy_bytes_and_history() -> None:
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    paths = ["en", "es", "LICENSE"]
    baseline = git("ls-tree", "-r", "-z", BASE, "--", *paths)
    assert git("ls-tree", "-r", "-z", "HEAD", "--", *paths) == baseline
    assert not git("diff", "--name-only", BASE, "--", *paths)
    for entry in baseline.rstrip(b"\0").split(b"\0"):
        metadata, raw_path = entry.split(b"\t", 1)
        path = ROOT / raw_path.decode()
        assert path.read_bytes() == git(
            "cat-file", "blob", metadata.split()[-1].decode()
        )


def test_legacy_inventory_counts() -> None:
    spanish = (ROOT / "es/index.md").read_bytes()
    assert spanish == (ROOT / "en/index.md").read_bytes()
    content = spanish.decode()
    depths = Counter(len(tabs) for tabs in re.findall(r"^(\t*)\d+\. ", content, re.M))
    assert depths == {0: 73, 1: 454, 2: 1359, 3: 1674, 4: 171, 5: 3}
    assert sum(depths.values()) == 3734
    refs = re.findall(r"\{([^{}]+)\}", content)
    assert len(refs) == 126
    assert all(ref.startswith("Gn ") for ref in refs)
    for language, count in (("en", 66), ("es", 73)):
        books = (ROOT / language / "books.md").read_text(encoding="utf-8")
        assert len(re.findall(r"^\* \[\[", books, re.M)) == count


def test_source_manifest_denies_uncleared_material() -> None:
    manifest = tomllib.loads((ROOT / "docs/sources.toml").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["public_export"] == {
        "default": "deny",
        "require": [
            "pinned_provenance",
            "verified_permission",
            "reviewed_scope",
            "required_notices",
        ],
    }
    sources = manifest["sources"]
    assert len(sources) == 8
    assert {source["id"] for source in sources} == {
        "ebible-web-catholic",
        "douay-rheims",
        "navarra",
        "openbible",
        "step",
        "legacy-navarra-index",
        "legacy-mappings",
        "legacy-john-extracts",
    }
    paths: list[str] = []
    for source in sources:
        if source["id"] == "ebible-web-catholic":
            assert source["license_status"] == "verified-numbered-text"
            assert (
                source["permission_status"]
                == source["review_status"]
                == "approved-scoped"
            )
        else:
            assert source["permission_status"] == source["license_status"] == "unknown"
            assert source["review_status"] == "pending"
        assert source["quarantine"] is True
        if source["id"].startswith("legacy-"):
            assert source["status"] == "historical"
            assert source["paths"]
            paths.extend(source["paths"])
        else:
            assert source["status"] == "candidate"
            assert source["paths"] == []
    tracked_paths = git("ls-tree", "-r", "--name-only", BASE, "--", "en", "es")
    assert sorted(paths) == sorted(tracked_paths.decode().splitlines())


@pytest.mark.parametrize("license_id", LICENSE_DIGESTS)
def test_authoritative_license_text(license_id: str) -> None:
    text = (ROOT / "LICENSES" / f"{license_id}.txt").read_bytes()
    assert hashlib.sha256(text).hexdigest() == LICENSE_DIGESTS[license_id]


def test_governance_document_links() -> None:
    documents = [ROOT / name for name in ("README.md", "AGENTS.md", "CONTRIBUTING.md")]
    documents.extend((ROOT / "docs").rglob("*.md"))
    for document in documents:
        for target in re.findall(
            r"\]\(([^ )]+)\)", document.read_text(encoding="utf-8")
        ):
            if "://" not in target:
                assert (document.parent / target).is_file(), (document, target)
