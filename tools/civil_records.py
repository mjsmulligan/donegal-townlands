"""Civil records source files: reading and validation (WP24).

This docstring is the technical reference for the civil source files. How entries are read and transcribed is in
docs/methods/source-profiles/civil-birth-register.md and civil-marriage-register.md, which also give the meaning of
each birth and marriage column. Entries enter only through tools/civil_add.py.

Files, in data/source/civil_records/: births.csv, marriages.csv, deaths.csv and batches.csv. They are append only
working source files, added to a few records at a time, and every addition is logged in batches.csv. Values are kept
as written. This module reads them and checks their integrity; it never changes them. The derived layer is
tools/civil_observations.py (ISO dates, surname families, townlands, observation IDs), written to
data/processed/civil_records/ and never into these files.

Principles.
  As written: no spelling is corrected, no date converted, no name split or normalised. Doubts go in `comment`.
  Graduated provenance: every row says how far it has been checked, and can move up but is never deleted.
  Append only: a change to a row is a correction with its reason in `comment`; a row that gains an entry number is
  renamed and the old ID kept in `previous_row_id`.
  A search is not a conclusion: batches.csv records what was read, and a record's absence from these files says
  nothing about the register.

Keys. row_id is CIV-<B|M|D>-<district>-<year>-<entry_no>: the district in lower case with no spaces, the year of
registration (the year of the event where no registration date is read) and a three digit entry number, for example
CIV-M-mountcharles-1878-006. The entry number is the number printed on the entry. It restarts each year in each
registrar's district, so district, year and entry together identify a record. A row from a research note without an
entry number gets CIV-<B|M|D>-prov-<serial>, and is renamed when the entry is found. IDs are never reused. image_id is
the number printed at the top of the register image, where there is one; one image can hold several entries.

Provenance (a row can only move up). study_note: a documented earlier transcription or research note, accepted as it
stands. site_transcript: copied from a record page (irishgenealogy.ie). image_read: read from the register image by an
assistant. image_checked: the user has confirmed the row against the image. All four are acceptable. Provenance says
how a row was acquired, not how certain any conclusion is.

Columns. COLUMNS below is the authority: each file has exactly those columns in that order. COMMON is shared:
row_id, record_type, previous_row_id, image_id, page_no (the page number printed or stamped on the page, where there
is one), entry_no, source_url, provenance, batch_id; every file ends with `comment` (reading doubts, marks, marginal
notes, struck words, anything odd). Births and marriages are described in their source profiles. Marriages carry superintendent_district, as births and deaths do, after batch_id.
  deaths.csv adds, in order: superintendent_district, registrar_district, union, county, date_died (the year written
  above the day and month stays with them), place_died, name, sex, condition, age (as written, for example
  "74 years"), rank, cause (with the duration and "Certified" where written), informant, informant_qualification (for
  example "Son of Deceased, Present at Death"), informant_residence, date_registered, registered_by. Where one printed
  column holds several things, each gets its own column in the order written. Confirmed against a full death register
  page (Laghey 1930, entries 324 to 333).
batches.csv has one row for each sourcing session: batch_id (B-YYYY-MM-DD-NN), date, added_by, method (a provenance
value), search_scope (what was searched or read), rows_added, files and note.

Rules. Privacy is applied by the source (births under 100 years, marriages under 75 and deaths under 50 are
withheld), so the repo applies no further age check to civil records. Register page images may be published, as resized
greyscale JPEGs: one image of each entry, civil-<kind>-<image_id>-<entry_no>.jpg (a birth image joins the page
headings to the entry's row; a whole page, civil-<kind>-<image_id>.jpg, is shown only where no entry image exists), in
docs/media/sources/civil-registers/, credited to the General Register Office (tools/credits.py, key gro, wording
agreed with the user on 2026-12-21). image_id gives the file name; the user keeps the originals. The files are not entered in data/source/manifest.csv,
because they change with every batch; batches.csv is their log. A study_note row that comes from a study table keeps
each cell as the study gives it, quotes the study's own row in `comment`, and states any assumption there. A new
surname spelling goes through data/reference/surname_variants.csv only after the user agrees it.

Open items. (1) The number printed top right of an image appears to identify it (the 1930 death page prints 04332987,
the 1878 marriage page 06058320) and is treated as image_id; the user has still to confirm it. (2) How irishgenealogy.ie
page copies are to be loaded in bulk. (3) A study's "Donegal district" is provisionally taken as the union
(agreed with the user on 2026-12-21); no district is written on those study rows.

check() tests, for the files as a whole:
  1. each file has exactly the columns of COLUMNS, in that order
  2. every row_id has the form CIV-<B|M|D>-<district>-<year>-<entry> or CIV-<B|M|D>-prov-<serial>, the letter
     matches the file and record_type, and no row_id repeats within or across files
  3. an entry number agrees with its row_id; a provisional row has none
  4. previous_row_id, where given, is a well formed ID that is not any row's current ID, and is used once
  5. provenance is one of study_note, site_transcript, image_read, image_checked, and a row read from an image
     carries an image_id
  6. batch_id names a row of batches.csv, and each batch's rows_added and files agree with the rows that carry it

These are structural and provenance checks. Whether a place, surname or person has been identified is not tested:
an unresolved association never fails a row. All four provenance values are acceptable.
"""
import csv
import datetime
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / 'data' / 'source' / 'civil_records'

PROVENANCE = ('study_note', 'site_transcript', 'image_read', 'image_checked')
IMAGE_PROVENANCE = ('image_read', 'image_checked')

COMMON = ['row_id', 'record_type', 'previous_row_id', 'image_id', 'page_no', 'entry_no', 'source_url', 'provenance', 'batch_id']
_SUP = ['superintendent_district']
_REG = ['registrar_district', 'union', 'county']
_PAIR = ['name', 'age', 'condition', 'rank', 'residence', 'father_name', 'father_rank']
COLUMNS = {
    'births': COMMON + _SUP + _REG + ['date_born', 'place_born', 'child_name', 'sex', 'father_name', 'father_residence',
                                      'mother_name', 'father_rank', 'informant', 'informant_qualification',
                                      'informant_residence', 'date_registered', 'registered_by', 'baptismal_name_added', 'comment'],
    'marriages': COMMON + _SUP + ['church'] + _REG + ['date_married', 'date_registered', 'registered_by']
                 + ['groom_' + c for c in _PAIR] + ['bride_' + c for c in _PAIR]
                 + ['minister', 'witness_1', 'witness_2', 'signed_by_mark', 'comment'],
    'deaths': COMMON + _SUP + _REG + ['date_died', 'place_died', 'name', 'sex', 'condition', 'age', 'rank', 'cause', 'informant',
                                      'informant_qualification', 'informant_residence', 'date_registered', 'registered_by', 'comment'],
}
BATCH_COLUMNS = ['batch_id', 'date', 'added_by', 'method', 'search_scope', 'rows_added', 'files', 'note']
LETTER = {'births': 'B', 'marriages': 'M', 'deaths': 'D'}
RECORD_TYPE = {'births': 'birth', 'marriages': 'marriage', 'deaths': 'death'}
DATE_FIELD = {'births': 'date_born', 'marriages': 'date_married', 'deaths': 'date_died'}

ID_FULL = re.compile(r'CIV-([BMD])-([a-z]+)-(\d{4})-(\d{3})')
ID_PROV = re.compile(r'CIV-([BMD])-prov-(\d{3,})')
BATCH_ID = re.compile(r'B-\d{4}-\d{2}-\d{2}-\d{2}')


def read(path):
    """(header, rows) of a CSV file, or ([], []) when it is absent."""
    path = pathlib.Path(path)
    if not path.is_file():
        return [], []
    with path.open(encoding='utf-8-sig', newline='') as h:
        reader = csv.reader(h)
        header = next(reader, [])
    with path.open(encoding='utf-8-sig', newline='') as h:
        rows = list(csv.DictReader(h))
    return header, rows


def load(directory=DIR):
    """{'births': rows, 'marriages': rows, 'deaths': rows, 'batches': rows}. Rows are dicts, values as written."""
    directory = pathlib.Path(directory)
    out = {name: read(directory / (name + '.csv'))[1] for name in COLUMNS}
    out['batches'] = read(directory / 'batches.csv')[1]
    return out


def year_in(text):
    """The first four digit year in a date as written ('16th February 1878', '1 Jan 1886', '1867'), else None."""
    m = re.search(r'\b(1[5-9]\d\d|20\d\d)\b', text or '')
    return int(m.group(1)) if m else None


def parse_id(row_id):
    """('B', district, year, entry) for a full ID, ('B', 'prov', None, serial) for a provisional one, else None."""
    m = ID_FULL.fullmatch(row_id or '')
    if m:
        return m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    m = ID_PROV.fullmatch(row_id or '')
    if m:
        return m.group(1), 'prov', None, int(m.group(2))
    return None


def check(directory=DIR):
    """Problems with the civil record source files, as a list of messages. Empty means they pass."""
    directory = pathlib.Path(directory)
    if not directory.is_dir():
        return []
    errors = []
    bheader, batches = read(directory / 'batches.csv')
    if (directory / 'batches.csv').is_file() and bheader != BATCH_COLUMNS:
        errors.append(f'batches.csv columns are {bheader}, expected {BATCH_COLUMNS}')
    batch_ids = {}
    for i, b in enumerate(batches, 2):
        where = f'batches.csv line {i}'
        bid = b.get('batch_id', '')
        if not BATCH_ID.fullmatch(bid):
            errors.append(f'{where}: batch_id {bid!r} must look like B-YYYY-MM-DD-NN')
        if bid in batch_ids:
            errors.append(f'{where}: batch_id {bid} repeats')
        batch_ids[bid] = b
        try:
            datetime.date.fromisoformat(b.get('date', ''))
        except ValueError:
            errors.append(f'{where}: date {b.get("date")!r} is not an ISO date')
        if b.get('method') not in PROVENANCE:
            errors.append(f'{where}: method {b.get("method")!r} is not a known provenance')
        if not (b.get('rows_added') or '').isdigit():
            errors.append(f'{where}: rows_added must be a whole number')
        for f in (x.strip() for x in (b.get('files') or '').split(',') if x.strip()):
            if f not in {n + '.csv' for n in COLUMNS}:
                errors.append(f'{where}: files names {f!r}, which is not a civil records file')

    seen_ids, previous, counts, files_used = {}, {}, {}, {}
    for name, columns in COLUMNS.items():
        header, rows = read(directory / (name + '.csv'))
        if (directory / (name + '.csv')).is_file() and header != columns:
            errors.append(f'{name}.csv columns do not match COLUMNS in tools/civil_records.py: got {header}, expected {columns}')
            continue
        for i, r in enumerate(rows, 2):
            where = f'{name}.csv line {i} ({r.get("row_id") or "no row_id"})'
            rid = r.get('row_id', '')
            parsed = parse_id(rid)
            if not parsed:
                errors.append(f'{where}: row_id must be CIV-{LETTER[name]}-<district>-<year>-<entry> or CIV-{LETTER[name]}-prov-<serial>')
            else:
                if parsed[0] != LETTER[name]:
                    errors.append(f'{where}: the letter in the row_id does not match {name}.csv')
                entry = (r.get('entry_no') or '').strip()
                if parsed[1] == 'prov':
                    if entry:
                        errors.append(f'{where}: a provisional row has no entry number; rename it when the entry is found')
                elif not entry.isdigit() or int(entry) != parsed[3]:
                    errors.append(f'{where}: entry_no {entry!r} does not agree with the row_id')
            if rid in seen_ids:
                errors.append(f'{where}: row_id repeats {seen_ids[rid]}')
            seen_ids[rid] = f'{name}.csv line {i}'
            if r.get('record_type') != RECORD_TYPE[name]:
                errors.append(f'{where}: record_type must be {RECORD_TYPE[name]}')
            prev = (r.get('previous_row_id') or '').strip()
            if prev:
                if not parse_id(prev):
                    errors.append(f'{where}: previous_row_id {prev!r} is not a well formed ID')
                if prev in previous:
                    errors.append(f'{where}: previous_row_id {prev} is already used by {previous[prev]}')
                previous[prev] = rid
            prov = r.get('provenance', '')
            if prov not in PROVENANCE:
                errors.append(f'{where}: provenance {prov!r} is not one of {", ".join(PROVENANCE)}')
            elif prov in IMAGE_PROVENANCE and not (r.get('image_id') or '').strip():
                errors.append(f'{where}: a row with provenance {prov} needs an image_id')
            url = (r.get('source_url') or '').strip()
            if url and not re.match(r'https?://', url):
                errors.append(f'{where}: source_url must be a web address')
            bid = r.get('batch_id', '')
            if bid not in batch_ids:
                errors.append(f'{where}: batch_id {bid!r} is not in batches.csv')
            else:
                counts[bid] = counts.get(bid, 0) + 1
                files_used.setdefault(bid, set()).add(name + '.csv')
    for prev, rid in previous.items():
        if prev in seen_ids:
            errors.append(f'{rid}: previous_row_id {prev} is also a current row_id; IDs are never reused')
    for bid, b in batch_ids.items():
        if (b.get('rows_added') or '').isdigit() and int(b['rows_added']) != counts.get(bid, 0):
            errors.append(f'batches.csv: {bid} says {b["rows_added"]} rows were added, the files hold {counts.get(bid, 0)}')
        listed = {x.strip() for x in (b.get('files') or '').split(',') if x.strip()}
        if listed != files_used.get(bid, set()):
            errors.append(f'batches.csv: {bid} lists files {sorted(listed)}, its rows are in {sorted(files_used.get(bid, set()))}')
    return errors


def check_repo():
    return check()


if __name__ == '__main__':
    problems = check()
    print('\n'.join(problems) or 'civil records: ok')
    raise SystemExit(1 if problems else 0)
