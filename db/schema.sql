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
