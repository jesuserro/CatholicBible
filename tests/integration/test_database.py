# SPDX-License-Identifier: Apache-2.0
import csv
import gzip
import io
import json
import os
import secrets
import subprocess
import tomllib
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from time import perf_counter
from uuid import uuid4
from zipfile import ZipFile

import psycopg
import pytest

from sacra73 import (
    catalogue,
    native_outlines,
    webc,
    webc_candidate,
    webc_load,
    webc_promote,
    webc_verify,
)
from sacra73.ingest import CANON, RELEASE_DIGESTS, RELEASE_MANIFEST, load_catalogue

pytestmark = pytest.mark.database
ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Database:
    compose: list[str]
    env: dict[str, str] = field(repr=False)
    port: int = 0

    def run(self, *args: str, data: bytes | None = None) -> bytes:
        result = subprocess.run(
            [*self.compose, *args],
            cwd=ROOT,
            env=self.env,
            input=data,
            capture_output=True,
            timeout=300,
            check=False,
        )
        if result.returncode:
            diagnostic = result.stderr.decode(errors="replace") + result.stdout.decode(
                errors="replace"
            )
            for key, value in self.env.items():
                if key.startswith("S73_"):
                    diagnostic = diagnostic.replace(value, "[redacted]")
            pytest.fail(f"Compose {args[0]} exited {result.returncode}\n{diagnostic}")
        return result.stdout

    def connect(
        self, role: str, *, dbname: str = "sacra73"
    ) -> psycopg.Connection[tuple[object, ...]]:
        return psycopg.connect(
            host="127.0.0.1",
            hostaddr="127.0.0.1",
            port=self.port,
            dbname=dbname,
            user=f"s73_{role}",
            password=self.env[f"S73_{role.upper()}_PASSWORD"],
            connect_timeout=5,
            sslmode="disable",
        )


@pytest.fixture
def database() -> Iterator[Database]:
    project = f"sacra73-db-test-{uuid4().hex[:12]}"
    compose = [
        "docker",
        "compose",
        "--profile",
        "migration",
        "--env-file",
        "/dev/null",
        "-f",
        "compose.test.yml",
        "-p",
        project,
    ]
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("COMPOSE_", "PG"))
    }
    env.update(
        {
            f"S73_{role}_PASSWORD": secrets.token_hex(24)
            for role in ("ADMIN", "OWNER", "INGEST", "READER")
        }
    )
    setup = Database(compose, env)
    config = json.loads(setup.run("config", "--format", "json", "--no-interpolate"))
    assert config["name"] == project
    assert config["volumes"]["pgdata"]["name"] == f"{project}_pgdata"
    assert not config["volumes"]["pgdata"].get("external")
    assert config["networks"]["default"]["name"] == f"{project}_default"
    assert not config["networks"]["default"].get("external")
    assert [
        (mount["source"], mount["target"])
        for mount in config["services"]["db"]["volumes"]
        if mount["type"] == "volume"
    ] == [("pgdata", "/var/lib/postgresql")]
    assert config["services"]["migrate"]["environment"]["LIQUIBASE_COMMAND_URL"] == (
        "jdbc:postgresql://db:5432/sacra73"
    )
    ports = config["services"]["db"]["ports"]
    assert len(ports) == 1
    assert ports[0]["host_ip"] == "127.0.0.1"
    assert "published" not in ports[0]
    assert all(
        mount["source"].startswith(str(ROOT / "db") + "/") and mount["read_only"]
        for service in config["services"].values()
        for mount in service.get("volumes", [])
        if mount["type"] == "bind"
    )
    try:
        setup.run("up", "-d", "--wait", "--wait-timeout", "60", "db")
        address = setup.run("port", "db", "5432").decode().strip()
        host, port = address.split(":")
        assert host == "127.0.0.1"
        yield Database(compose, env, int(port))
    finally:
        setup.run("down", "--volumes", "--timeout", "5")


def records(conn: psycopg.Connection[tuple[object, ...]]) -> list[dict[str, object]]:
    return [
        dict(position=position, id=book_id, testament=testament, en=en, es=es)
        for position, book_id, testament, en, es in conn.execute(
            """
            SELECT m.position, m.book_id, m.testament, en.label, es.label
            FROM scripture.canon_member m
            JOIN scripture.book_name en USING (canon_id, book_id)
            JOIN scripture.book_name es USING (canon_id, book_id)
            WHERE m.canon_id = %s AND en.language = 'en' AND es.language = 'es'
            ORDER BY m.position
            """,
            (CANON,),
        )
    ]


def check_passages(owner: psycopg.Connection[tuple[object, ...]]) -> None:
    owner.execute(
        """
        INSERT INTO source.revision VALUES ('test', '1', repeat('0',64), 'synthetic');
        INSERT INTO scripture.versification VALUES
            ('source-v','1','test','1'), ('target-v','1','test','1');
        INSERT INTO scripture.chapter VALUES
            ('source-v','1','GEN',1), ('target-v','1','GEN',1),
            ('target-v','1','EXO',1);
        INSERT INTO scripture.verse VALUES
            ('source-v','1','GEN',1,1,0), ('source-v','1','GEN',1,2,0),
            ('target-v','1','GEN',1,1,1), ('target-v','1','GEN',1,1,2),
            ('target-v','1','EXO',1,1,0);
        INSERT INTO scripture.edition VALUES ('synthetic','test','1','source-v','1');
        INSERT INTO scripture.verse_text VALUES
            ('synthetic','test','1','source-v','1','GEN',1,1,0,'native','i','a',NULL,'fixture');
        INSERT INTO scripture.passage VALUES
            ('single','source-v','1'), ('missing','source-v','1'),
            ('segments','target-v','1');
        INSERT INTO scripture.passage_span VALUES
            ('single','source-v','1',1,'GEN',1,1,0,1,1,0),
            ('missing','source-v','1',1,'GEN',1,2,0,1,2,0),
            ('segments','target-v','1',1,'GEN',1,1,1,1,1,2),
            ('segments','target-v','1',2,'EXO',1,1,0,1,1,0);
        INSERT INTO scripture.passage_mapping VALUES
            ('split','test','1','single','source-v','1','segments','target-v','1','split'),
            ('join','test','1','segments','target-v','1','single','source-v','1','join'),
            ('omit','test','1','missing','source-v','1',NULL,'target-v','1','omission');
        """
    )
    assert owner.execute(
        "SELECT position, book_id FROM scripture.passage_span"
        " WHERE passage_id = 'segments' ORDER BY position"
    ).fetchall() == [(1, "GEN"), (2, "EXO")]
    with pytest.raises(psycopg.errors.CheckViolation), owner.transaction():
        owner.execute(
            "INSERT INTO scripture.passage_span"
            " VALUES ('segments','target-v','1',3,'GEN',1,1,2,1,1,1)"
        )
    with pytest.raises(psycopg.errors.CheckViolation), owner.transaction():
        owner.execute(
            "UPDATE scripture.passage_mapping SET to_passage = NULL"
            " WHERE mapping_id = 'split'"
        )
    assert owner.execute(
        "SELECT count(*) FROM source.publication_approval WHERE source_id = 'test'"
    ).fetchone() == (0,)
    owner.rollback()


def test_postgresql_foundation(
    database: Database, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PGHOSTADDR", "192.0.2.1")
    database.run("run", "--rm", "--build", "migrate")
    database.run("run", "--rm", "migrate")

    with database.connect("owner") as owner:
        assert owner.execute("SHOW server_version_num").fetchone() == ("190000",)
        assert owner.execute(
            "SELECT id FROM databasechangelog ORDER BY orderexecuted"
        ).fetchall() == [
            ("001-foundation",),
            ("002-native-scripture",),
            ("003-native-outlines",),
        ]
        for role in ("s73_owner", "s73_ingest", "s73_reader"):
            assert owner.execute(
                "SELECT rolsuper, rolcreatedb, rolcreaterole"
                " FROM pg_roles WHERE rolname = %s",
                (role,),
            ).fetchone() == (False, False, False)
        # Verify rollback preserves the unexpected row.
        owner.execute(
            "INSERT INTO source.revision VALUES ('other', '1', repeat('0',64), 'test')"
        )
        owner.execute("INSERT INTO scripture.book VALUES ('ZZZ')")
        owner.execute(
            "INSERT INTO scripture.canon_member"
            " VALUES ('sacra73','ZZZ',1,'OT','other','1')"
        )
        owner.commit()
        with (
            database.connect("ingest") as ingest,
            pytest.raises(ValueError, match="conflicting catalogue membership"),
        ):
            load_catalogue(ingest)
        assert owner.execute("SELECT book_id FROM scripture.book").fetchall() == [
            ("ZZZ",)
        ]
        assert owner.execute("SELECT count(*) FROM source.revision").fetchone() == (1,)
        assert owner.execute(
            "SELECT count(*) FROM source.publication_approval"
        ).fetchone() == (0,)
        owner.execute("DELETE FROM scripture.canon_member")
        owner.execute("DELETE FROM scripture.book")
        owner.execute("DELETE FROM source.revision")
        owner.commit()

    with database.connect("owner") as owner:
        owner.execute(
            "INSERT INTO source.revision"
            " VALUES (%s, 'conflicting', repeat('0',64), 'test')",
            (catalogue.SOURCE_ID,),
        )
        owner.commit()
        with (
            database.connect("ingest") as ingest,
            pytest.raises(ValueError, match="conflicting catalogue source revision"),
        ):
            load_catalogue(ingest)
        assert owner.execute("SELECT version FROM source.revision").fetchall() == [
            ("conflicting",)
        ]
        owner.execute("DELETE FROM source.revision")

    with database.connect("ingest") as ingest:
        load_catalogue(ingest)
        before = ingest.execute(
            "SELECT xmin, * FROM scripture.book_name ORDER BY 2,3,4"
        ).fetchall()
        load_catalogue(ingest)
        assert (
            ingest.execute(
                "SELECT xmin, * FROM scripture.book_name ORDER BY 2,3,4"
            ).fetchall()
            == before
        )
        with pytest.raises(psycopg.errors.InsufficientPrivilege), ingest.transaction():
            ingest.execute("DELETE FROM scripture.book")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), ingest.transaction():
            ingest.execute("CREATE TABLE scripture.unexpected (id int)")

    files = catalogue.export_files()
    for name, digest in RELEASE_DIGESTS.items():
        assert catalogue.sha256(files[name]) == digest
    with database.connect("reader") as reader:
        rows = records(reader)
        assert rows == json.loads(files["books.json"])
        assert [
            {key: "" if value is None else str(value) for key, value in row.items()}
            for row in rows
        ] == list(csv.DictReader(io.StringIO(files["books.csv"].decode())))
        assert Counter(row["testament"] for row in rows) == {"OT": 46, "NT": 27}
        assert reader.execute(
            "SELECT count(*) FROM scripture.book_name"
        ).fetchone() == (146,)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), reader.transaction():
            reader.execute("INSERT INTO scripture.book VALUES ('ZZZ')")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), reader.transaction():
            reader.execute("SELECT * FROM scripture.verse_text")

    with database.connect("owner") as owner:
        assert owner.execute(
            "SELECT provenance_uri FROM source.revision"
        ).fetchall() == [(RELEASE_MANIFEST,)]
        with pytest.raises(psycopg.errors.CheckViolation), owner.transaction():
            owner.execute("INSERT INTO scripture.book VALUES ('ESG')")
        with pytest.raises(psycopg.errors.ForeignKeyViolation), owner.transaction():
            owner.execute(
                "INSERT INTO scripture.verse VALUES ('unknown','1','GEN',1,1,0)"
            )
        owner.execute(
            "UPDATE source.publication_approval SET license = 'conflict'"
            " WHERE format = 'CSV'"
        )
        owner.commit()
        with (
            database.connect("ingest") as ingest,
            pytest.raises(ValueError, match="conflicting catalogue rights"),
        ):
            load_catalogue(ingest)
        assert owner.execute(
            "SELECT license FROM source.publication_approval WHERE format = 'CSV'"
        ).fetchone() == ("conflict",)
        owner.execute(
            "UPDATE source.publication_approval SET license = 'CC0-1.0'"
            " WHERE format = 'CSV'"
        )

    with database.connect("owner") as owner:
        check_passages(owner)
        assert owner.execute(
            "SELECT count(*) FROM scripture.verse_text"
        ).fetchone() == (0,)

    archive = tmp_path / "catalogue.dump"
    archive.write_bytes(
        database.run("exec", "-T", "db", "pg_dump", "-U", "s73_owner", "-Fc", "sacra73")
    )
    database.run(
        "exec",
        "-T",
        "db",
        "createdb",
        "-U",
        "postgres",
        "-O",
        "s73_owner",
        "s73_restore",
    )
    database.run(
        "exec",
        "-T",
        "db",
        "psql",
        "-X",
        "-U",
        "postgres",
        "-d",
        "s73_restore",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        "REVOKE ALL ON DATABASE s73_restore FROM PUBLIC;"
        " GRANT CONNECT ON DATABASE s73_restore TO s73_ingest, s73_reader;"
        " REVOKE ALL ON SCHEMA public FROM PUBLIC;",
    )
    database.run(
        "exec",
        "-T",
        "db",
        "pg_restore",
        "-U",
        "s73_owner",
        "--exit-on-error",
        "--single-transaction",
        "-d",
        "s73_restore",
        data=archive.read_bytes(),
    )
    with database.connect("reader", dbname="s73_restore") as reader:
        assert records(reader) == rows
        with pytest.raises(psycopg.errors.InsufficientPrivilege), reader.transaction():
            reader.execute("INSERT INTO scripture.book VALUES ('ZZZ')")
    with database.connect("owner", dbname="s73_restore") as owner:
        assert owner.execute(
            "SELECT format, license FROM source.publication_approval ORDER BY format"
        ).fetchall() == [("CSV", "CC0-1.0"), ("JSON", "CC0-1.0")]
        assert owner.execute(
            "SELECT id FROM databasechangelog ORDER BY orderexecuted"
        ).fetchall() == [
            ("001-foundation",),
            ("002-native-scripture",),
            ("003-native-outlines",),
        ]


def test_webc_ingest_transaction(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    database.run("run", "--rm", "--build", "migrate")
    book = webc.parse_book(
        "synthetic.usfm",
        b"\\id PSA fixture\n\\c 1\n\\d Title.\n\\v 1-2 Example.\n",
        "PSA",
        1,
        1,
    )
    books = [book]
    monkeypatch.setattr(
        webc_load, "SILVER_SHA256", webc_load.snapshot_digest(webc_load.records(books))
    )
    monkeypatch.setattr(
        webc_load,
        "STRUCTURAL_SHA256",
        webc_load.snapshot_digest((webc_load.structural_records(books),)),
    )
    with database.connect("ingest") as ingest:
        load_catalogue(ingest)
        with pytest.raises(PermissionError):
            webc_load.load(ingest, books)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), ingest.transaction():
            webc_load.authorize(ingest)
    with database.connect("owner") as owner:
        webc_load.authorize(owner)
    with database.connect("ingest") as ingest:
        duplicate = replace(book, structural=(book.structural[0], book.structural[0]))
        with monkeypatch.context() as patched:
            patched.setattr(
                webc_load,
                "STRUCTURAL_SHA256",
                webc_load.snapshot_digest((webc_load.structural_records([duplicate]),)),
            )
            with pytest.raises(psycopg.errors.UniqueViolation):
                webc_load.load(ingest, [duplicate])
        assert ingest.execute(
            "SELECT COUNT(*) FROM scripture.native_book"
        ).fetchone() == (0,)
        ingest.rollback()
        first = webc_load.load(ingest, books)
        assert first.inserted
        second = webc_load.load(ingest, books)
        assert not second.inserted
        assert first.source_sha256 == second.database_sha256
        assert first.structural_sha256 == second.database_structural_sha256
        with pytest.raises(psycopg.errors.InsufficientPrivilege), ingest.transaction():
            ingest.execute("UPDATE scripture.native_unit SET wording = 'changed'")
    with database.connect("owner") as owner:
        check_outline_constraints(owner, book)
    with database.connect("owner") as owner:
        owner.execute(
            "UPDATE scripture.native_structural_unit SET wording = 'conflict fixture'"
        )
    with database.connect("ingest") as ingest:
        with pytest.raises(ValueError, match="conflicts"):
            webc_load.load(ingest, books)
        assert ingest.execute(
            "SELECT wording FROM scripture.native_structural_unit"
        ).fetchall() == [("conflict fixture",)]
    with (
        database.connect("reader") as reader,
        pytest.raises(psycopg.errors.InsufficientPrivilege),
    ):
        reader.execute("SELECT * FROM scripture.native_structural_unit")


@pytest.mark.skipif(
    os.environ.get("S73_FULL_WEBC") != "1",
    reason="requires private pinned eBible snapshots",
)
def test_webc_full_source(database: Database) -> None:
    raw = ROOT / ".webc" / f"{webc.DIGEST}.zip"
    usfx = ROOT / ".webc" / f"{webc.USFX_DIGEST}.zip"
    candidate = ROOT / ".webc" / f"candidate-{uuid4().hex[:12]}"
    started = perf_counter()
    books, inventory = webc.parse(raw)
    parsing = perf_counter() - started
    started = perf_counter()
    private_markers = webc_verify.verify_source(raw, books)
    comparison = webc_verify.compare_usfx(usfx, books)
    assert comparison == {
        "matched": 35408,
        "structural_matched": 139,
        "coordinate_differences": 0,
        "wording_differences": 0,
    }
    validated = perf_counter() - started
    database.run(
        "run",
        "--rm",
        "--build",
        "migrate",
        "--search-path=/liquibase/changelog",
        "--changelog-file=schema.sql",
        "update-count",
        "--count=2",
    )
    with database.connect("owner") as owner:
        assert owner.execute(
            "SELECT id FROM databasechangelog ORDER BY orderexecuted"
        ).fetchall() == [
            ("001-foundation",),
            ("002-native-scripture",),
        ]
    with database.connect("owner") as owner:
        webc_load.authorize(owner)
    with database.connect("ingest") as ingest:
        load_catalogue(ingest)
        started = perf_counter()
        first = webc_load.load(ingest, books)
        first_seconds = perf_counter() - started
        started = perf_counter()
        second = webc_load.load(ingest, books)
        second_seconds = perf_counter() - started
        assert first.inserted and not second.inserted
        assert first.source_sha256 == first.database_sha256 == second.database_sha256
    assert (
        first.structural_sha256
        == first.database_structural_sha256
        == second.database_structural_sha256
    )
    database.run("run", "--rm", "migrate")
    check_native_outline(
        database, raw, usfx, books, candidate.with_name(candidate.name + "-outline")
    )
    database.run(
        "exec",
        "-T",
        "db",
        "createdb",
        "-U",
        "postgres",
        "-O",
        "s73_owner",
        "s73_webc_candidate",
    )
    started = perf_counter()
    with database.connect("owner", dbname="s73_webc_candidate") as publisher:
        webc_candidate.write_publication_db(publisher, books)
    publication_copy = perf_counter() - started

    def dump(form: str) -> bytes:
        # The psql restrict token is deterministic for this isolated, trusted source.
        token = "Sacra73WEBC" + webc.REVISION.replace("-", "")
        extra = ["--restrict-key", token] if form == "plain" else []
        return database.run(
            "exec",
            "-T",
            "db",
            "pg_dump",
            "-U",
            "s73_owner",
            "--no-owner",
            "--no-acl",
            "--schema=webc",
            f"--format={form}",
            *extra,
            "s73_webc_candidate",
        )

    timings = webc_candidate.build_candidate(candidate, books, dump)
    started = perf_counter()
    expected = list(webc_candidate.projection(books))
    assert (
        json.loads((candidate / "webc.json").read_bytes())["native_units"] == expected
    )
    assert [
        json.loads(row) for row in (candidate / "webc.jsonl").read_bytes().splitlines()
    ] == expected
    with (candidate / "webc.csv").open(newline="", encoding="utf-8") as stream:
        assert list(csv.DictReader(stream)) == [
            {key: "" if value is None else str(value) for key, value in row.items()}
            for row in expected
        ]
    txt = (candidate / "webc.txt").read_text(encoding="utf-8")
    cursor = 0
    for book in books:
        md = (candidate / "markdown" / f"{book.units[0].native_book}.md").read_text(
            "utf-8"
        )
        for unit in webc_candidate.source_order(book):
            lines = "".join(f"    {line}\n" for line in unit.wording.split("\n"))
            if (
                f"**{webc_candidate.display_label(unit)}**\n\n{lines}\n"
                f"^{unit.locator.replace('.', '-')}\n" not in md
            ):
                raise ValueError(f"{unit.locator}: Markdown reconstruction differs")
            suffix = (
                "" if isinstance(unit, webc.Unit) else f" {unit.kind} (\\{unit.marker})"
            )
            block = f"[{unit.locator}{suffix}]\n{unit.wording}\n\n"
            found = txt.find(block, cursor)
            if found == -1:
                raise ValueError(f"{unit.locator}: TXT reconstruction differs")
            cursor = found + len(block)
    projection_validation = perf_counter() - started

    candidate_digest = webc.digest((candidate / "manifest.json").read_bytes())
    staged = candidate.with_name(candidate.name.replace("candidate-", "upload-"))
    registry = tomllib.loads((ROOT / "docs/sources.toml").read_text("utf-8"))
    webc_promote.stage(candidate, candidate_digest, staged, books, registry)
    with ZipFile(staged / "webc-markdown.zip") as zipped:
        markdown = {f"markdown/{b.units[0].native_book}.md" for b in books}
        assert len(markdown) == 73
        assert set(zipped.namelist()) == markdown | {
            "NOTICE.txt",
            "CC0-1.0.txt",
            "metadata.json",
        }
        for name in markdown:
            assert zipped.read(name) == (candidate / name).read_bytes()
    checksums = (staged / "SHA256SUMS").read_text().splitlines()
    assert {line.split("  ")[1] for line in checksums} == {
        file.name for file in staged.iterdir() if file.name != "SHA256SUMS"
    }
    for line in checksums:
        checksum, name = line.split("  ")
        assert webc.digest((staged / name).read_bytes()) == checksum

    started = perf_counter()
    for dbname, artifact in (
        ("webc_restore_sql", "webc.sql"),
        ("webc_restore_dump", "webc.dump"),
    ):
        database.run(
            "exec", "-T", "db", "createdb", "-U", "postgres", "-O", "s73_owner", dbname
        )
        if artifact.endswith(".sql"):
            data = gzip.decompress((staged / "webc.sql.gz").read_bytes())
            args = [
                "psql",
                "-X",
                "-v",
                "ON_ERROR_STOP=1",
                "--single-transaction",
                "-f",
                "-",
            ]
        else:
            data = (staged / artifact).read_bytes()
            args = [
                "pg_restore",
                "--no-owner",
                "--no-acl",
                "--exit-on-error",
                "--single-transaction",
            ]
            toc = database.run(
                "exec",
                "-T",
                "db",
                "pg_restore",
                "--list",
                data=data,
            )
            assert b" native_unit " in toc and b" edition " in toc
            assert all(
                name not in toc for name in (b"native_chapter", b"book_name", b"ACL")
            )
        database.run(
            "exec",
            "-T",
            "db",
            *args,
            "-U",
            "s73_owner",
            "-d",
            dbname,
            data=data,
        )
        with database.connect("owner", dbname=dbname) as restored:
            webc_candidate.check_publication_db(restored, books)
            assert restored.execute(
                """
                SELECT schemaname, tablename FROM pg_tables
                WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
                ORDER BY schemaname, tablename
                """
            ).fetchall() == [("webc", "edition"), ("webc", "native_unit")]
    restore_seconds = perf_counter() - started
    evidence = {
        "parsing_seconds": parsing,
        "source_validation_seconds": validated,
        "first_copy_seconds": first.copy_seconds,
        "first_load_seconds": first_seconds,
        "first_load_validation_and_overhead_seconds": first_seconds
        - first.copy_seconds,
        "rerun_seconds": second_seconds,
        "rerun_copy_seconds": second.copy_seconds,
        "publication_copy_and_validation_seconds": publication_copy,
        "projection_seconds": timings,
        "projection_validation_seconds": projection_validation,
        "restore_checks_seconds": restore_seconds,
        "database_sha256": first.database_sha256,
        "source_sha256": first.source_sha256,
        "comparison": comparison,
        "private_unnumbered_markers": private_markers,
        "structural_sha256": first.structural_sha256,
        "database_structural_sha256": first.database_structural_sha256,
        "candidate_manifest_sha256": candidate_digest,
        "publishable_manifest_sha256": webc.digest(
            (staged / "manifest.json").read_bytes()
        ),
        "source_archive": {"bytes": raw.stat().st_size, "members": inventory},
    }
    evidence_path = candidate.with_suffix(".validation.json")
    evidence_path.write_bytes(catalogue.json_bytes(evidence))
    print(f"WEBC evidence: {evidence_path}; upload staging: {staged}")
    print(f"WEBC candidate manifest SHA-256: {candidate_digest}")


def check_native_outline(
    database: Database, raw: Path, usfx: Path, books: list[webc.Book], out: Path
) -> None:
    recovered, snapshot = native_outlines.recover(raw, usfx)
    assert recovered == books
    assert tuple(map(len, snapshot.rows())) == (257, 151, 149, 2853, 149)
    assert (
        snapshot.digest()
        == "df2783814ea191ed03c4120c9a223d3faabe099508ffc4c96f34b9b2dd131eb2"
    )
    assert [len(books), sum(len(book.chapters) for book in books)] == [73, 1328]
    reviewer, reviewed_on = "Disposable test reviewer", date(2026, 12, 12)
    with database.connect("owner") as owner:
        assert native_outlines.load(
            owner,
            books,
            snapshot,
            reviewer=reviewer,
            reviewed_on=reviewed_on,
            dry_run=True,
        )
        assert owner.execute("SELECT count(*) FROM outline.revision").fetchone() == (0,)
        assert native_outlines.load(
            owner,
            books,
            snapshot,
            reviewer=reviewer,
            reviewed_on=reviewed_on,
            dry_run=False,
        )
        assert not native_outlines.load(
            owner,
            books,
            snapshot,
            reviewer=reviewer,
            reviewed_on=reviewed_on,
            dry_run=False,
        )
    for role in ("reader", "ingest"):
        with (
            database.connect(role) as conn,
            pytest.raises(psycopg.errors.InsufficientPrivilege),
        ):
            conn.execute("SELECT * FROM outline.marker")
    database.run(
        "exec",
        "-T",
        "db",
        "createdb",
        "-U",
        "postgres",
        "-O",
        "s73_owner",
        "outline_restore",
    )
    dump = database.run(
        "exec", "-T", "db", "pg_dump", "-U", "s73_owner", "-Fc", "sacra73"
    )
    database.run(
        "exec",
        "-T",
        "db",
        "pg_restore",
        "-U",
        "s73_owner",
        "--exit-on-error",
        "--single-transaction",
        "-d",
        "outline_restore",
        data=dump,
    )
    with database.connect("owner", dbname="outline_restore") as restored:
        assert not native_outlines.load(
            restored,
            books,
            snapshot,
            reviewer=reviewer,
            reviewed_on=reviewed_on,
            dry_run=True,
        )
    check_outline_export(out, snapshot)


def check_outline_export(out: Path, snapshot: native_outlines.Snapshot) -> None:
    native_outlines.export_candidate(out, snapshot)
    duplicate = out.with_name(out.name + "-repeat")
    native_outlines.export_candidate(duplicate, snapshot)
    files = {f.name: f.read_bytes() for f in out.iterdir()}
    assert files == {f.name: f.read_bytes() for f in duplicate.iterdir()}
    assert set(files) == {
        "outline.json",
        "outline-manifest.json",
        "NOTICE.txt",
        "SHA256SUMS",
    }
    for line in files["SHA256SUMS"].decode().splitlines():
        checksum, name = line.split("  ")
        assert webc.digest(files[name]) == checksum
    manifest = json.loads(files["outline-manifest.json"])
    technical = json.loads((ROOT / "releases/v0.4.0.json").read_bytes())
    assert technical["datasets"][-1]["manifest_sha256"] == webc.digest(
        files["outline-manifest.json"]
    )
    assert manifest["wording_dataset"] == technical["datasets"][1]
    assert manifest["approval"]["snapshot_sha256"] == snapshot.digest()
    for name in ("outline.json", "NOTICE.txt"):
        assert manifest["artifacts"][name] == {
            "bytes": len(files[name]),
            "sha256": webc.digest(files[name]),
        }

    with (ROOT / "docs/sources.toml").open("rb") as stream:
        registry = tomllib.load(stream)
    for approval_field in (
        "archive_sha256",
        "usfx_sha256",
        "snapshot_sha256",
        "factual_scope",
        "format",
    ):
        with pytest.raises(PermissionError):
            native_outlines.require_outline_approval(
                {
                    **registry,
                    "native_outline_approval": [
                        {**native_outlines.APPROVAL, approval_field: "unexpected"},
                    ],
                },
                snapshot,
            )
    with pytest.raises(PermissionError):
        native_outlines.export_candidate(
            out.with_name("denied-" + out.name), replace(snapshot, links=[])
        )
    assert not out.with_name("denied-" + out.name).exists()
    check_outline_projection(files["outline.json"], snapshot)


def check_outline_projection(data: bytes, snapshot: native_outlines.Snapshot) -> None:
    assert all(
        value not in data
        for value in (b".webc", b".usfm", b"wording", b"Navarra", b"FRT")
    )
    doc = json.loads(data)
    assert set(doc) == {
        "schema_version",
        "outline_id",
        "edition_id",
        "source",
        "source_revision",
        "markers",
        "sections",
        "links",
        "passages",
    }
    assert doc["markers"] == [
        dict(book=book, code=code, start_byte=start, end_byte=end)
        for _, _, _, book, start, end, code, _ in snapshot.markers
    ]
    linked = {link["section_id"] for link in doc["links"]}
    assert len(doc["sections"]) == len(snapshot.sections)
    for section, (section_id, position, parent, _) in zip(
        doc["sections"], snapshot.sections, strict=True
    ):
        marker = doc["markers"][section["marker_position"] - 1]
        code = marker["code"]
        assert section_id == f"{marker['book']}:{code}:{marker['start_byte']}"
        assert section == {
            "id": section_id,
            "position": position,
            "parent_position": parent,
            "marker_position": section["marker_position"],
            "kind": {
                "is1": "introduction",
                "d": "structural-anchor",
                "p": "structural-anchor",
            }.get(code, "section-heading"),
        }
        assert (section_id in linked) == (code != "is1")
    assert doc["links"] == [
        dict(
            section_id=section,
            position=position,
            passage_id=passage,
            start_basis=start,
            end_basis=end,
            boundary_origin=(
                "sacra73-inference" if start == "inferred" else "source-anchor"
            ),
        )
        for section, position, passage, start, end in snapshot.links
    ]
    assert [p["id"] for p in doc["passages"]] == [row[0] for row in snapshot.passages]
    spans: list[tuple[object, ...]] = []
    for passage in doc["passages"]:
        assert set(passage) == {"id", "spans"}
        for span in passage["spans"]:
            assert set(span) == {"position", "kind", "locator"}
            assert span["kind"] in {"numbered", "structural"}
            numbered = span["kind"] == "numbered"
            spans.append(
                (
                    passage["id"],
                    span["position"],
                    *webc_load.KEY,
                    span["locator"] if numbered else None,
                    None if numbered else span["locator"],
                )
            )
    assert spans == snapshot.spans


def check_outline_constraints(
    owner: psycopg.Connection[tuple[object, ...]], book: webc.Book
) -> None:
    snapshot = native_outlines.Snapshot([], [], [], [], [])
    marker = book.structural[0]
    native_outlines.recover_book(
        book,
        [native_outlines.Marker(marker.marker, marker.offset, marker.end)],
        snapshot,
    )
    assert native_outlines.load(
        owner,
        [book],
        snapshot,
        reviewer="Synthetic fixture",
        reviewed_on=date(2026, 12, 12),
        dry_run=False,
    )
    with (
        pytest.raises(psycopg.errors.RaiseException, match="immutable"),
        owner.transaction(),
    ):
        owner.execute(
            "INSERT INTO outline.section VALUES (%s, 1, 'another', 2, NULL, "
            "jsonb_build_object('a', 1))",
            (native_outlines.OUTLINE,),
        )
    with pytest.raises(psycopg.errors.CheckViolation), owner.transaction():
        owner.execute(
            "INSERT INTO outline.section VALUES (%s, 2, 'cycle', 1, 1, "
            "jsonb_build_object('a', 1))",
            (native_outlines.OUTLINE,),
        )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), owner.transaction():
        owner.execute(
            "INSERT INTO outline.section VALUES (%s, 2, 'orphan', 2, 1, "
            "jsonb_build_object('a', 1))",
            (native_outlines.OUTLINE,),
        )
    with (
        pytest.raises(psycopg.errors.RaiseException, match="immutable"),
        owner.transaction(),
    ):
        owner.execute(
            "INSERT INTO scripture.native_passage_span "
            "SELECT passage_id, 2, edition_id, source_id, source_version, "
            "numbered_locator, structural_locator FROM scripture.native_passage_span"
        )
    with pytest.raises(psycopg.errors.CheckViolation), owner.transaction():
        owner.execute(
            "INSERT INTO scripture.native_passage VALUES ('bad-bound',%s,%s,%s)",
            webc_load.KEY,
        )
        owner.execute(
            "INSERT INTO scripture.native_passage_span "
            "VALUES ('bad-bound',0,%s,%s,%s,%s,NULL)",
            (*webc_load.KEY, book.units[0].locator),
        )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), owner.transaction():
        owner.execute(
            "INSERT INTO outline.revision VALUES (%s, 3, 2, repeat('a',64),"
            " 'test', 'test', CURRENT_DATE, 'private')",
            (native_outlines.OUTLINE,),
        )
    with (
        pytest.raises(psycopg.errors.RaiseException, match="repeats"),
        owner.transaction(),
    ):
        owner.execute(
            "INSERT INTO outline.revision "
            "SELECT outline_id, 2, 1, content_sha256, 'same', reviewer, "
            "reviewed_on, rights "
            "FROM outline.revision"
        )
    with owner.transaction():
        owner.execute(
            "INSERT INTO outline.section "
            "SELECT outline_id, 2, section_id, position, parent_position, evidence "
            "FROM outline.section"
        )
        owner.execute(
            "INSERT INTO outline.title "
            "SELECT outline_id, revision, section_id, 'es', 'Título' "
            "FROM outline.section WHERE revision = 2"
        )
        owner.execute(
            "INSERT INTO outline.revision "
            "SELECT outline_id, 2, 1, repeat('b', 64), 'add title', reviewer, "
            "reviewed_on, rights FROM outline.revision WHERE revision = 1"
        )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), owner.transaction():
        owner.execute(
            "INSERT INTO scripture.native_passage VALUES ('bad',%s,%s,%s)",
            webc_load.KEY,
        )
        owner.execute(
            "INSERT INTO scripture.native_passage_span"
            " VALUES ('bad',1,%s,%s,%s,'missing',NULL)",
            webc_load.KEY,
        )
