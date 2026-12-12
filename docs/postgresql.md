# PostgreSQL operations

The Director activates the canonical database after reviewing the exact
candidate and the isolated restore evidence. Use the canonical checkout on
the registered WSL Docker host. Keep one canonical Compose project named
`sacra73-canonical` with volume `sacra73-canonical-pg19`. PostgreSQL 19
stores its cluster in `/var/lib/postgresql/19/docker` under the mounted
`/var/lib/postgresql` parent. Never run `down -v` against the canonical
project or delete its volume during routine maintenance.

## Start, migrate, and stop

Set the four independent, randomly generated passwords in a local
`.env.database` file with mode 0600. The keys are `S73_ADMIN_PASSWORD`,
`S73_OWNER_PASSWORD`, `S73_INGEST_PASSWORD`, and `S73_READER_PASSWORD`.
Use single-line random values, for example hex strings from
`openssl rand -hex 32`. Keep the file in local operator storage and off Git.
Avoid `docker compose config` with expanded secrets and keep container
inspection access restricted to trusted Docker operators.

Run these commands from the canonical checkout after activation approval.

```sh
s73() { docker compose -p sacra73-canonical --env-file .env.database -f compose.yml "$@"; }
s73 up -d --wait db
s73 ps db
s73 exec -T db pg_isready -h 127.0.0.1 -U postgres -d sacra73
s73 run --rm --build migrate
s73 port db 5432
s73 stop db
```

`postgres` bootstraps the database and roles. `s73_owner` owns the
database and runs Liquibase, `s73_ingest` can select and insert approved
catalogue records, and `s73_reader` can select catalogue tables. Only the
migration role manages the schema. The admin role remains available to the
trusted operator. Bootstrap runs once on an empty volume. Changing the env
file does not change existing role passwords. Rotate them with an authenticated
`psql` session and `\password ROLE`, then update the corresponding local
configuration. If bootstrap fails, check logs and verify all roles before
continuing. A later start can skip initialization on an already-created cluster.

The port is dynamically assigned on loopback. After migration and specific
Director approval to load the catalogue, configure an owner-readable libpq
password file with the loopback host, published port, `sacra73` database and
`s73_ingest` user. Use `PGPASSFILE` for its path and pass only the port to
the loader.

```sh
uv sync --locked
port=$(s73 port db 5432)
PGPASSFILE="$PWD/.env.pgpass" PYTHONPATH=src uv run --no-sync \
  python -m sacra73.ingest --port "${port##*:}"
```

The loader checks the committed TSV and rights policy through the catalogue
exporter, then compares the CSV and JSON digests with v0.1.1. It inserts
and compares provenance, approvals, membership and names inside one
transaction. Conflicts abort the transaction. An advisory lock serializes
concurrent loader runs. The supported loader runs under `s73_ingest` and
holds its lock through transaction commit.

## Back up and restore

Set `S73_BACKUP_DIR` to an existing private local directory. NAS writes
require separate operator activation. Write a custom-format dump to a
temporary file in that directory, verify its table of contents, then rename
it. This preserves PostgreSQL object ownership and grants. Cluster-level
roles and database-level privileges are established separately by bootstrap.

```sh
(
  set -eu
  umask 077
  backup=$(mktemp "${S73_BACKUP_DIR:?Set a private backup directory}/sacra73.XXXXXXXX")
  trap 'rm -f -- "$backup"' EXIT
  s73 exec -T db pg_dump -U s73_owner -Fc sacra73 > "$backup"
  s73 exec -T db pg_restore --list < "$backup" > /dev/null
  mv -- "$backup" "$backup.dump"
)
```

Restore into a separately provisioned isolated cluster using the same
bootstrap roles and an empty `sacra73` database. Let `restore` denote
the explicit Compose command for that isolated project. Validate the
database and its ACLs before considering a recovery cutover. A restore
includes the Liquibase history, so start with bootstrap only. Use
`--single-transaction` to avoid leaving partially restored objects.

```sh
restore exec -T db pg_restore -U s73_owner --exit-on-error \
  --single-transaction -d sacra73 < "$dump"
```

`make db-check` runs the automated local restore drill. It uses
`compose.test.yml` with a uniquely named `sacra73-db-test-…` project, a
project-scoped volume and Docker network, a dynamic loopback port, and
generated credentials. It verifies those boundaries before starting Docker
services. The fixture bypasses local env files and connects only to its
resolved port. Teardown runs against that exact test project, including
when a check fails. The test restores the dump into an empty second
database within that disposable cluster and checks catalogue equality,
approval and migration records, and the reader's restricted grants.

## Pinned upstream components

- PostgreSQL `19.0-trixie` index `sha256:4ea94de574c17f0372722806c949757050fbb1cd7648410fe45d6bba275cc00e`.
  [PostgreSQL versioning policy](https://www.postgresql.org/support/versioning/)
- Liquibase Community `5.0.5` index `sha256:215960c6d9530618ebd13d89fdd350df624b99c6f553d91a8ca4656baea2df1f`.
  The upstream image runs as UID 1001. The local Dockerfile adds pgJDBC
  42.7.15 with a pinned SHA-256. [Liquibase release](https://github.com/liquibase/liquibase/releases/tag/v5.0.5) · [pgJDBC artifact](https://repo.maven.apache.org/maven2/org/postgresql/postgresql/42.7.15/)

## WEBC ingestion

Use the [WEBC review procedure](webc.md) for isolated end-to-end testing.
The full-source smoke uses the same disposability checks as the foundation
test, plus a separate projection-only database and two restore databases.
It reads the pinned archives from the ignored private directory and uses
the generated test project’s port and passwords.

After separate Director approval for canonical activation and a verified
backup, apply migration 002 and load the approved catalogue. The unpublished 002 now
includes `scripture.native_structural_unit`. Recreate disposable clusters
that used the earlier development checksum before running this revision. Using the
verified database port and the appropriate owner connection in a private
`PGPASSFILE`, register the approved source archive, edition and native
versification. Run the same command with the ingest connection to load it.

```sh
archive="$HOME/.local/share/sacra73/webc/69d34bc4ecbc086aa966abc71ee1513ffe95dbfd5a3a410eddd7896b1b7c019b.zip"
PYTHONPATH=src uv run --no-sync python -m sacra73.webc_load "$archive" \
  --port "${port##*:}" --authorize
PYTHONPATH=src uv run --no-sync python -m sacra73.webc_load "$archive" \
  --port "${port##*:}"
```

Register one exact authorization per edition and source revision as
`s73_owner`. The loader uses `s73_ingest`, a transaction-scoped lock, a
pinned Silver digest, COPY and exact readback. A repeat with identical
records performs no writes. A conflicting or partial revision aborts.
The ingest role cannot change wording or create WEBC ingestion
authorizations. It retains its existing catalogue permissions.

Before cleaning up the task worktree, the Director copies the pinned
archives and private evidence to a mode-0700 directory at
`~/.local/share/sacra73/webc/`, outside either checkout. Verify SHA-256
after copying and keep the digest-named archives read-only. Use that
private USFM pin for any later canonical activation.

Canonical WEBC access remains under the migration owner’s control.
The existing reader role receives no native table grants in this wave.
After separate review of the canonical data and access scope, the owner
can expose only the approved edition, revision and columns through a
dedicated read surface with explicit grants to intended readers. Avoid
granting reader access to the underlying native tables, which can later
contain additional editions or revisions.
