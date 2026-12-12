--liquibase formatted sql
-- SPDX-License-Identifier: Apache-2.0

--changeset sacra73:001-foundation
CREATE SCHEMA source;
CREATE SCHEMA scripture;

CREATE TABLE source.revision (
    source_id text NOT NULL CHECK (source_id <> ''),
    version text NOT NULL CHECK (version <> ''),
    sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    provenance_uri text NOT NULL CHECK (provenance_uri <> ''),
    PRIMARY KEY (source_id, version)
);

-- A missing decision conveys no publication permission.
CREATE TABLE source.publication_approval (
    source_id text NOT NULL,
    version text NOT NULL,
    format text NOT NULL CHECK (format <> ''),
    license text NOT NULL CHECK (license <> ''),
    reviewer text NOT NULL CHECK (reviewer <> ''),
    decided_on date NOT NULL,
    scope text NOT NULL CHECK (scope <> ''),
    PRIMARY KEY (source_id, version, format),
    FOREIGN KEY (source_id, version) REFERENCES source.revision
);

CREATE TABLE scripture.book (
    -- IDs in this table belong to the sacra73 namespace.
    book_id text PRIMARY KEY CHECK (book_id ~ '^[A-Z0-9]{3}$' AND book_id NOT IN ('ESG', 'DAG'))
);

CREATE TABLE scripture.canon_member (
    canon_id text NOT NULL CHECK (canon_id <> ''),
    book_id text NOT NULL REFERENCES scripture.book,
    position smallint NOT NULL CHECK (position > 0),
    testament text NOT NULL CHECK (testament IN ('OT', 'NT')),
    source_id text NOT NULL,
    source_version text NOT NULL,
    PRIMARY KEY (canon_id, book_id),
    UNIQUE (canon_id, position),
    FOREIGN KEY (source_id, source_version) REFERENCES source.revision
);

CREATE TABLE scripture.book_name (
    canon_id text NOT NULL,
    book_id text NOT NULL,
    language text NOT NULL CHECK (language <> ''),
    label text NOT NULL CHECK (btrim(label) <> ''),
    PRIMARY KEY (canon_id, book_id, language),
    FOREIGN KEY (canon_id, book_id) REFERENCES scripture.canon_member
);

CREATE TABLE scripture.versification (
    versification_id text NOT NULL CHECK (versification_id <> ''),
    version text NOT NULL CHECK (version <> ''),
    source_id text NOT NULL,
    source_version text NOT NULL,
    PRIMARY KEY (versification_id, version),
    FOREIGN KEY (source_id, source_version) REFERENCES source.revision
);

CREATE TABLE scripture.edition (
    edition_id text NOT NULL CHECK (edition_id <> ''),
    source_id text NOT NULL,
    source_version text NOT NULL,
    versification_id text NOT NULL,
    versification_version text NOT NULL,
    PRIMARY KEY (edition_id, source_id, source_version),
    UNIQUE (edition_id, source_id, source_version, versification_id, versification_version),
    FOREIGN KEY (source_id, source_version) REFERENCES source.revision,
    FOREIGN KEY (versification_id, versification_version) REFERENCES scripture.versification
);

CREATE TABLE scripture.chapter (
    versification_id text NOT NULL,
    version text NOT NULL,
    book_id text NOT NULL REFERENCES scripture.book,
    chapter integer NOT NULL CHECK (chapter > 0),
    PRIMARY KEY (versification_id, version, book_id, chapter),
    FOREIGN KEY (versification_id, version) REFERENCES scripture.versification
);

CREATE TABLE scripture.verse (
    versification_id text NOT NULL,
    version text NOT NULL,
    book_id text NOT NULL,
    chapter integer NOT NULL,
    verse integer NOT NULL CHECK (verse >= 0),
    -- Segment 0 denotes the whole verse. Positive values order segments.
    segment integer NOT NULL DEFAULT 0 CHECK (segment >= 0),
    PRIMARY KEY (versification_id, version, book_id, chapter, verse, segment),
    FOREIGN KEY (versification_id, version, book_id, chapter) REFERENCES scripture.chapter
);

CREATE TABLE scripture.verse_text (
    edition_id text NOT NULL,
    source_id text NOT NULL,
    source_version text NOT NULL,
    versification_id text NOT NULL,
    version text NOT NULL,
    book_id text NOT NULL,
    chapter integer NOT NULL,
    verse integer NOT NULL,
    segment integer NOT NULL,
    native_book text NOT NULL CHECK (native_book <> ''),
    native_chapter text NOT NULL CHECK (native_chapter <> ''),
    native_verse text NOT NULL CHECK (native_verse <> ''),
    native_segment text CHECK (native_segment <> ''),
    wording text NOT NULL CHECK (wording <> ''),
    PRIMARY KEY (edition_id, source_id, source_version, book_id, chapter, verse, segment),
    UNIQUE NULLS NOT DISTINCT
        (edition_id, source_id, source_version, native_book, native_chapter, native_verse, native_segment),
    FOREIGN KEY (edition_id, source_id, source_version, versification_id, version)
        REFERENCES scripture.edition (edition_id, source_id, source_version, versification_id, versification_version),
    FOREIGN KEY (versification_id, version, book_id, chapter, verse, segment) REFERENCES scripture.verse
);

CREATE TABLE scripture.passage (
    passage_id text NOT NULL CHECK (passage_id <> ''),
    versification_id text NOT NULL,
    version text NOT NULL,
    PRIMARY KEY (passage_id, versification_id, version),
    FOREIGN KEY (versification_id, version) REFERENCES scripture.versification
);

CREATE TABLE scripture.passage_span (
    passage_id text NOT NULL,
    versification_id text NOT NULL,
    version text NOT NULL,
    position integer NOT NULL CHECK (position > 0),
    book_id text NOT NULL,
    first_chapter integer NOT NULL,
    first_verse integer NOT NULL,
    first_segment integer NOT NULL,
    last_chapter integer NOT NULL,
    last_verse integer NOT NULL,
    last_segment integer NOT NULL,
    PRIMARY KEY (passage_id, versification_id, version, position),
    FOREIGN KEY (passage_id, versification_id, version) REFERENCES scripture.passage,
    FOREIGN KEY (versification_id, version, book_id, first_chapter, first_verse, first_segment)
        REFERENCES scripture.verse,
    FOREIGN KEY (versification_id, version, book_id, last_chapter, last_verse, last_segment)
        REFERENCES scripture.verse,
    CHECK ((first_chapter, first_verse, first_segment) <= (last_chapter, last_verse, last_segment))
);

CREATE TABLE scripture.passage_mapping (
    mapping_id text PRIMARY KEY CHECK (mapping_id <> ''),
    source_id text NOT NULL,
    source_version text NOT NULL,
    from_passage text NOT NULL,
    from_versification text NOT NULL,
    from_version text NOT NULL,
    to_passage text,
    to_versification text NOT NULL,
    to_version text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('equivalent', 'split', 'join', 'omission', 'uncertain')),
    CHECK ((kind = 'omission') = (to_passage IS NULL)),
    FOREIGN KEY (source_id, source_version) REFERENCES source.revision,
    FOREIGN KEY (from_passage, from_versification, from_version) REFERENCES scripture.passage,
    FOREIGN KEY (to_versification, to_version) REFERENCES scripture.versification,
    FOREIGN KEY (to_passage, to_versification, to_version) REFERENCES scripture.passage
);

CREATE INDEX verse_text_coordinate ON scripture.verse_text
    (versification_id, version, book_id, chapter, verse, segment);
CREATE INDEX passage_mapping_from ON scripture.passage_mapping (from_passage, from_versification, from_version);
CREATE INDEX passage_mapping_to ON scripture.passage_mapping (to_passage, to_versification, to_version);

GRANT USAGE ON SCHEMA source, scripture TO s73_ingest;
GRANT SELECT, INSERT ON source.revision, source.publication_approval,
    scripture.book, scripture.canon_member, scripture.book_name TO s73_ingest;
GRANT USAGE ON SCHEMA scripture TO s73_reader;
GRANT SELECT ON scripture.book, scripture.canon_member, scripture.book_name TO s73_reader;

--changeset sacra73:002-native-scripture
CREATE TABLE source.ingestion_authorization (
    edition_id text NOT NULL,
    source_id text NOT NULL,
    source_version text NOT NULL,
    archive_sha256 text NOT NULL CHECK (archive_sha256 ~ '^[0-9a-f]{64}$'),
    title text NOT NULL CHECK (title <> ''),
    language text NOT NULL CHECK (language <> ''),
    edition_version text NOT NULL CHECK (edition_version <> ''),
    PRIMARY KEY (edition_id, source_id, source_version),
    FOREIGN KEY (edition_id, source_id, source_version) REFERENCES scripture.edition
);

CREATE TABLE scripture.native_book (
    edition_id text NOT NULL,
    source_id text NOT NULL,
    source_version text NOT NULL,
    native_book text NOT NULL CHECK (native_book <> ''),
    book_id text NOT NULL REFERENCES scripture.book,
    source_position integer NOT NULL CHECK (source_position > 0),
    member text NOT NULL CHECK (member <> ''),
    member_sha256 text NOT NULL CHECK (member_sha256 ~ '^[0-9a-f]{64}$'),
    PRIMARY KEY (edition_id, source_id, source_version, native_book),
    UNIQUE (edition_id, source_id, source_version, source_position),
    UNIQUE (edition_id, source_id, source_version, book_id),
    FOREIGN KEY (edition_id, source_id, source_version) REFERENCES source.ingestion_authorization
);

CREATE TABLE scripture.native_chapter (
    edition_id text NOT NULL,
    source_id text NOT NULL,
    source_version text NOT NULL,
    native_book text NOT NULL,
    chapter_label text NOT NULL CHECK (chapter_label <> ''),
    position integer NOT NULL CHECK (position > 0),
    PRIMARY KEY (edition_id, source_id, source_version, native_book, chapter_label),
    UNIQUE (edition_id, source_id, source_version, native_book, position),
    FOREIGN KEY (edition_id, source_id, source_version, native_book)
        REFERENCES scripture.native_book
);

CREATE TABLE scripture.native_unit (
    edition_id text NOT NULL,
    source_id text NOT NULL,
    source_version text NOT NULL,
    native_book text NOT NULL,
    chapter_label text NOT NULL,
    locator text NOT NULL CHECK (locator <> ''),
    verse_label text NOT NULL CHECK (verse_label <> ''),
    first_verse integer NOT NULL CHECK (first_verse >= 0),
    first_segment text NOT NULL,
    last_verse integer NOT NULL,
    last_segment text NOT NULL,
    position integer NOT NULL CHECK (position > 0),
    start_byte integer NOT NULL CHECK (start_byte >= 0),
    end_byte integer NOT NULL CHECK (end_byte > start_byte),
    wording text NOT NULL,
    PRIMARY KEY (edition_id, source_id, source_version, locator),
    UNIQUE (edition_id, source_id, source_version, native_book, position),
    UNIQUE (edition_id, source_id, source_version, native_book, chapter_label, verse_label),
    FOREIGN KEY (edition_id, source_id, source_version, native_book, chapter_label)
        REFERENCES scripture.native_chapter,
    CHECK ((first_verse, first_segment COLLATE "C") <= (last_verse, last_segment COLLATE "C"))
);

GRANT SELECT ON source.ingestion_authorization, scripture.edition TO s73_ingest;
GRANT SELECT, INSERT ON scripture.native_book, scripture.native_chapter,
    scripture.native_unit TO s73_ingest;

-- Added to the unpublished schema revision 2 before canonical activation.
CREATE TABLE scripture.native_structural_unit (
    edition_id text NOT NULL,
    source_id text NOT NULL,
    source_version text NOT NULL,
    native_book text NOT NULL,
    chapter_label text NOT NULL,
    locator text NOT NULL CHECK (locator <> ''),
    kind text NOT NULL,
    marker text NOT NULL,
    start_byte integer NOT NULL CHECK (start_byte >= 0),
    end_byte integer NOT NULL CHECK (end_byte > start_byte),
    wording text NOT NULL CHECK (wording <> ''),
    PRIMARY KEY (edition_id, source_id, source_version, locator),
    UNIQUE (edition_id, source_id, source_version, native_book, start_byte),
    FOREIGN KEY (edition_id, source_id, source_version, native_book, chapter_label)
        REFERENCES scripture.native_chapter,
    CHECK (
        (native_book = 'PSA' AND marker = 'd' AND
            ((chapter_label = '119' AND kind = 'psalm-acrostic-title')
             OR (chapter_label <> '119' AND kind = 'psalm-superscription')))
        OR (native_book = 'SIR' AND chapter_label = '51'
            AND marker = 'p' AND kind = 'sirach-prayer-heading')
    )
);

GRANT SELECT, INSERT ON scripture.native_structural_unit TO s73_ingest;
