# WEBC dataset 0.2.0: downloads and queries

The approved v0.3.0 download set represents the World English Bible (Catholic)
2020 stable text edition, source revision 2026-12-07, language `en-US`. See the
[release notes](../releases/v0.3.0.md) and [source record](webc.md). The release
assets are available after publication on [GitHub Releases](https://github.com/jesuserro/sacra73/releases).

Choose one representation of the same 35,547 source units:

| Asset | Use |
| --- | --- |
| `webc-markdown.zip` | 73 Markdown book files, with source locators and notices |
| `webc.txt.gz` | Plain-text reading in source order |
| `webc.csv.gz` | Tabular import |
| `webc.json.gz` | Structured document with edition metadata |
| `webc.jsonl.gz` | Streaming one source unit per line |
| `webc.sql.gz` | PostgreSQL SQL restore |
| `webc.dump` | PostgreSQL custom-format restore |

Keep `manifest.json`, `NOTICE.txt`, `CC0-1.0.txt` and `SHA256SUMS` with the
selected download. Compare its SHA-256 against the listed filename in
`SHA256SUMS`; for the complete download set run `sha256sum --check SHA256SUMS`.
The publisher's Public Domain dedication covers the approved Bible wording;
CC0-1.0 applies only to the project-authored factual metadata. Other source
headings, notes and auxiliary matter are outside this dataset's scope.

## Restore a standalone PostgreSQL database

Use PostgreSQL 19 client and server tools with an empty database you own.
Configure credentials outside shell history. Choose **one** restore route:

```sh
createdb sacra73_webc
pg_restore --no-owner --no-acl --exit-on-error --single-transaction \
  --dbname=sacra73_webc webc.dump
```

Or, for the SQL asset in a separate empty database:

```sh
createdb sacra73_webc_sql
gzip -dc webc.sql.gz | psql -X -v ON_ERROR_STOP=1 --single-transaction \
  --dbname=sacra73_webc_sql
```

The public dump contains only `webc.edition` and `webc.native_unit` and does
not require the internal canonical schemas or roles. It is not a backup of
Sacra73's operational database.

```sql
SELECT unit_type, count(*)
FROM webc.native_unit
GROUP BY unit_type
ORDER BY unit_type;

SELECT locator, unit_type, wording
FROM webc.native_unit
WHERE native_book = 'PSA' AND chapter = '119'
ORDER BY source_book_position, start_byte;
```

Expected counts: 35,408 numbered verses or ranges (including 29 empty units),
116 Psalm superscriptions, 22 Psalm acrostic titles and one Sirach 51 prayer
heading. The latter 139 units have no verse number. In CSV their absent numeric
fields are empty; in JSON and SQL they are null. Order by source book position
and byte offset rather than sorting native locators lexically. A verse range
carries its wording once; no artificial verses fill source numbering gaps.
`book` is the Sacra73 identity and `native_book` preserves the edition code
(e.g. `EST` vs `ESG`). Byte offsets refer to the pinned source member, not the
projected text or a different translation.
