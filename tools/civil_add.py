"""Add civil records to the source files, one logged batch at a time (WP24; the file contract is tools/civil_records.py,
the transcription instructions are docs/methods/source-profiles/civil-marriage-register.md and civil-birth-register.md).

This tool is the way records are added: it refuses a row that
lacks something the schema needs, and lists what it lacks as questions for the user. It never writes a provisional ID
for a new row from an image or a site page. A place or surname that is not yet resolved never blocks a row: it is
listed for review and kept as recorded.

  python tools/civil_add.py add INTAKE.csv --method image_checked --scope "what was read" [--note "..."] [--apply]
  python tools/civil_add.py rename OLD_ROW_ID --district D --entry N --year Y [--image-id I] [--apply]

`add` is a dry run until `--apply`. INTAKE.csv has a `kind` column (birth, marriage or death), any of the columns of
that kind's file except row_id, record_type, previous_row_id, provenance and batch_id, and an optional `replaces` column
naming an earlier row of the same kind that this entry moves up (a study_note row, say, now read from its image). Values
are kept as written.

The method says how far the rows have been checked: `image_read` (read by an assistant), `image_checked` (the user has
confirmed the transcription against the image, in the session), `site_transcript` (copied from a record page) or
`study_note` (a documented research note, accepted as it stands). A study_note row needs its event date, the principal
name or names and its research basis in `comment`; without a district, entry number and year it takes a provisional ID.

A row that replaces another takes the new ID, keeps the earlier ID in previous_row_id and keeps its original batch_id,
so the earlier batch still counts its rows. Its comment carries the earlier comment and every value that differs.

Nothing is written unless the whole result passes tools/civil_records.py (columns, unique IDs, provenance, batches).
No registration date is needed: without one the year in the row ID is the event's. After `--apply` the derived files are rebuilt with tools/civil_observations.py build.
"""
import argparse
import csv
import datetime
import pathlib
import re
import shutil
import sys
import tempfile

try:
    from tools import civil_dates as cd, civil_records as cr
except ImportError:                  # run from the tools folder
    import civil_dates as cd
    import civil_records as cr

KINDS = {'birth': 'births', 'marriage': 'marriages', 'death': 'deaths'}
AUTO = ('row_id', 'record_type', 'previous_row_id', 'provenance', 'batch_id')
RANK = {'study_note': 0, 'site_transcript': 1, 'image_read': 2, 'image_checked': 3}
REQUIRED = {
    'births': ['registrar_district', 'entry_no', 'image_id', 'date_born', 'place_born', 'mother_name'],
    'marriages': ['registrar_district', 'entry_no', 'image_id', 'church', 'date_married', 'groom_name', 'bride_name'],
    'deaths': ['registrar_district', 'entry_no', 'image_id', 'date_died', 'place_died', 'name'],
}
EVENT_DATE = cr.DATE_FIELD
PRINCIPAL = {'births': ('child_name', 'mother_name'), 'marriages': ('groom_name', 'bride_name'), 'deaths': ('name',)}
NOT_COMPARED = set(cr.COMMON) | {'comment'}
ADDED_BY = {'study_note': "assistant, from the user's research notes",
            'image_read': 'assistant, from images supplied by the user',
            'image_checked': 'assistant, from images supplied by the user and checked by the user in the session',
            'site_transcript': 'assistant, from record pages supplied by the user'}


def slug(district):
    return re.sub(r'[^a-z]', '', (district or '').lower())


def squash(text):
    return re.sub(r'\s+', ' ', (text or '').strip()).casefold()


def read_intake(path):
    with pathlib.Path(path).open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def load_all(directory):
    return {name: cr.read(pathlib.Path(directory) / (name + '.csv')) for name in cr.COLUMNS}


def write_rows(path, columns, rows):
    with pathlib.Path(path).open('w', encoding='utf-8', newline='') as h:
        w = csv.DictWriter(h, fieldnames=columns, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def next_batch_id(batches, day):
    taken = [int(b['batch_id'][-2:]) for b in batches if b['batch_id'].startswith(f'B-{day}-')]
    return f'B-{day}-{(max(taken) + 1) if taken else 1:02d}'


def next_serial(name, rows):
    pat = re.compile(r'CIV-%s-prov-(\d+)' % cr.LETTER[name])
    used = [int(m.group(1)) for r in rows for m in [pat.fullmatch(r['row_id'])] if m]
    used += [int(m.group(1)) for r in rows for m in [pat.fullmatch(r.get('previous_row_id') or '')] if m]
    return max(used or [0]) + 1


def make_id(name, row):
    """The full row_id of a complete row, or None."""
    district = slug(row.get('registrar_district'))
    entry = (row.get('entry_no') or '').strip()
    year = cr.year_in(row.get('date_registered')) or cr.year_in(row.get(EVENT_DATE[name]))
    if not (district and entry.isdigit() and year):
        return None
    return f'CIV-{cr.LETTER[name]}-{district}-{year}-{int(entry):03d}'


def questions_for(name, row, method):
    """What the user still has to say before this row can be accepted: structure and provenance only."""
    out = []
    date_col = EVENT_DATE[name]
    written = (row.get(date_col) or '').strip()
    if written and not cr.year_in(written):
        out.append(f'{date_col.replace("_", " ")} with a four digit year')
    elif cd.impossible(written):
        out.append(f'{date_col.replace("_", " ")} as a date that exists (got {written!r})')
    if method == 'study_note':
        names = ('groom_name', 'bride_name') if name == 'marriages' else (
            ('child_name', 'father_name', 'mother_name') if name == 'births' else ('name',))
        for col in (date_col, 'comment'):
            if not (row.get(col) or '').strip():
                out.append('the research basis (comment)' if col == 'comment' else col.replace('_', ' '))
        if name == 'marriages':
            out += [c.replace('_', ' ') for c in names if not (row.get(c) or '').strip()]
        elif not any((row.get(c) or '').strip() for c in names):
            out.append(' or '.join(c.replace('_', ' ') for c in names))
        entry = (row.get('entry_no') or '').strip()
        if entry and not (entry.isdigit() and make_id(name, row)):
            out.append("the registrar's district, entry number (digits) and year together, or a blank entry number")
        return out
    need = list(REQUIRED[name])
    if method == 'site_transcript':
        need = [c if c != 'image_id' else 'source_url' for c in need]
    labels = {'registrar_district': "the registrar's district (the page head)", 'entry_no': 'the entry number',
              'image_id': 'the number printed on the image', 'source_url': 'the record page address',
              'date_registered': 'when it was registered'}
    for col in need:
        if not (row.get(col) or '').strip():
            out.append(labels.get(col, col.replace('_', ' ')))
    if (row.get('entry_no') or '').strip() and not row['entry_no'].strip().isdigit():
        out.append('the entry number as digits')
    if not out and not make_id(name, row):
        out.append("the registrar's district, for the row ID")
    return out


def compare(old, new, columns):
    diffs = []
    for col in columns:
        if col in NOT_COMPARED:
            continue
        if (old.get(col) or '').strip() and squash(old[col]) != squash(new.get(col)):
            diffs.append(f'{col}: earlier {old[col].strip()!r}, now {(new.get(col) or "").strip()!r}')
    return diffs


def event_key(name, row):
    people = ' '.join(squash(row.get(c)) for c in PRINCIPAL[name] if (row.get(c) or '').strip())
    return (squash(row.get(EVENT_DATE[name])), people)


class Plan:
    def __init__(self):
        self.ok = True
        self.new = []         # (name, row)
        self.moved = []       # (name, old_id, new_row, diffs)
        self.renamed = []
        self.questions = []   # (line, row summary, [what])
        self.errors = []
        self.review = []      # things the user decides, found by the derived layer
        self.batch = None

    def fail(self, msg):
        self.ok = False
        self.errors.append(msg)


def plan_add(intake, directory, method, scope, note='', today=None):
    today = today or datetime.date.today()
    plan = Plan()
    if method not in RANK:
        plan.fail(f'method must be one of {", ".join(RANK)}')
        return plan
    if not scope.strip():
        plan.fail('--scope is required: say what was read, so a search is never taken for a conclusion')
        return plan
    data = load_all(directory)
    held = {name: [dict(r) for r in rows] for name, (_h, rows) in data.items()}
    ids = {r['row_id']: (name, r) for name, rows in held.items() for r in rows}
    batches = cr.read(pathlib.Path(directory) / 'batches.csv')[1]
    batch_id = next_batch_id(batches, today.isoformat())
    seen_ids = {}
    for line, raw in enumerate(intake, 2):
        kind = (raw.get('kind') or '').strip().lower()
        if kind not in KINDS:
            plan.fail(f'intake line {line}: kind must be birth, marriage or death')
            continue
        name = KINDS[kind]
        columns = cr.COLUMNS[name]
        unknown = [c for c in raw if c not in columns and c not in ('kind', 'replaces') and c is not None]
        bad = [c for c in unknown if c] + [c for c in raw if c in AUTO]
        if bad:
            plan.fail(f'intake line {line}: {", ".join(sorted(set(bad)))} is not a column the tool takes for a {kind}')
            continue
        row = {c: (raw.get(c) or '').strip() for c in columns}
        row.update(provenance=method, record_type=kind)
        missing = questions_for(name, row, method)
        if missing:
            plan.questions.append((line, f'{kind} {" / ".join(row.get(c, "") for c in PRINCIPAL[name] if row.get(c))}', missing))
            continue
        old_id = (raw.get('replaces') or '').strip()
        row['row_id'] = make_id(name, row) if (row.get('entry_no') or '').strip() else None
        if not row['row_id']:                  # only a study_note row gets this far without an entry ID
            if old_id:
                plan.fail(f'intake line {line}: a row that replaces {old_id} needs its district, entry number and year')
                continue
            row['row_id'] = f'CIV-{cr.LETTER[name]}-prov-{next_serial(name, held[name]):03d}'
        if row['row_id'] in seen_ids:
            plan.fail(f'intake line {line}: {row["row_id"]} repeats intake line {seen_ids[row["row_id"]]}')
            continue
        seen_ids[row['row_id']] = line
        if cr.ID_FULL.fullmatch(row['row_id']) and not cr.year_in(row.get('date_registered')):
            row['comment'] = ' '.join(x for x in [row['comment'], 'No registration date read; the year in the row ID is that of the event.'] if x)
        clash = ids.get(row['row_id'])
        if clash and not (old_id and clash[1]['row_id'] == old_id):
            plan.fail(f'intake line {line}: {row["row_id"]} is already held; a record is not added twice')
            continue
        if old_id:
            if old_id not in ids or ids[old_id][0] != name:
                plan.fail(f'intake line {line}: replaces {old_id}, which is not a held {kind}')
                continue
            old = ids[old_id][1]
            if RANK[method] < RANK.get(old['provenance'], 0):
                plan.fail(f'intake line {line}: {old_id} is {old["provenance"]}; a row only moves up')
                continue
            diffs = compare(old, row, columns)
            earlier = (old.get('comment') or '').strip()
            row['previous_row_id'] = old_id
            row['batch_id'] = old['batch_id']
            row['comment'] = ' '.join(x for x in [
                row['comment'],
                f'Moved up from {old_id} ({old["provenance"]}) on {today.isoformat()} as {row["row_id"]}.',
                ('Differs from the earlier row: ' + '; '.join(diffs) + '.') if diffs else 'Agrees with the earlier row where it had a value.',
                ('Earlier comment: ' + earlier) if earlier else ''] if x)
            plan.moved.append((name, old_id, row, diffs))
            held[name] = [row if r['row_id'] == old_id else r for r in held[name]]
            ids.pop(old_id)
            ids[row['row_id']] = (name, row)
            continue
        dup = next((r for r in held[name] if event_key(name, r) == event_key(name, row) and event_key(name, row)[0]), None)
        if dup:
            plan.fail(f'intake line {line}: looks like {dup["row_id"]} (same date and name). If it is the same record, '
                      f'put {dup["row_id"]} in a `replaces` column so the row moves up; otherwise say how they differ')
            continue
        row['batch_id'] = batch_id
        plan.new.append((name, row))
        held[name].append(row)
        ids[row['row_id']] = (name, row)
    if plan.questions or plan.errors:
        plan.ok = False
        return plan
    files = sorted({name + '.csv' for name, _ in plan.new})
    moved_note = ('Moved up, keeping their earlier batch: ' + '; '.join(f'{o} to {r["row_id"]}' for _n, o, r, _d in plan.moved) + '.') if plan.moved else ''
    plan.batch = {'batch_id': batch_id, 'date': today.isoformat(), 'added_by': ADDED_BY[method], 'method': method,
                  'search_scope': scope.strip(), 'rows_added': str(len(plan.new)), 'files': ','.join(files),
                  'note': ' '.join(x for x in [note.strip(), moved_note] if x)}
    plan.held = held
    plan.batches = batches + [plan.batch]
    return plan


def stage(plan, directory, tmp):
    """Write the result to a copy and test it. Returns the problems."""
    tmp = pathlib.Path(tmp)
    for name, columns in cr.COLUMNS.items():
        write_rows(tmp / (name + '.csv'), columns, plan.held[name])
    write_rows(tmp / 'batches.csv', cr.BATCH_COLUMNS, plan.batches)
    return cr.check(tmp)


def review_places(plan, tmp, today=None, with_evidence=False):
    """Places and surnames in the new rows that are unresolved. Reported for review; they never block a row."""
    try:
        from tools import civil_observations as co
    except ImportError:
        import civil_observations as co
    wanted = {r['row_id'] for _n, r in plan.new} | {r['row_id'] for _n, _o, r, _d in plan.moved}
    obs = [o for o in co.observations(directory=tmp) if o['row_id'] in wanted]
    places = {}
    for o in obs:
        if o['place_as_written'] and o['place_status'] in ('unmatched', 'ambiguous'):
            places.setdefault(o['place_as_written'], (o['place_status'], []))[1].append(o['row_id'])
    surnames = sorted({f"{o['surname_as_recorded']} ({o['family_status']})" for o in obs
                       if o['surname_as_recorded'] and o['family_status'] != 'listed'})
    return (places, surnames, surname_evidence(obs)) if with_evidence else (places, surnames)


def surname_evidence(obs):
    """Local frequency evidence (tools/surname_evidence.py) for each new surname no dictionary row holds. It informs the
    review and never blocks a row. A failure to build the evidence is reported as one line, not raised."""
    try:
        try:
            from tools import surname_evidence as se
        except ImportError:
            import surname_evidence as se
        index = se.Index()
    except Exception as exc:
        return [f'surname evidence not available: {exc}']
    found = {}
    for o in obs:
        s = o['surname_as_recorded']
        if s and o['family_status'] != 'listed':
            ids = found.setdefault(s, set())
            if o['logainm_id'] and o['role'] in ('groom', 'bride'):
                ids.add(o['logainm_id'])
    lines = [f'{s}: ' + se.evidence_line(index, s, ids) for s, ids in sorted(found.items(), key=lambda kv: kv[0].casefold())]
    leads = {}
    for o in obs:
        if o['role'] in ('groom', 'bride') and o['place_as_written'] and o['place_status'] == 'unmatched':
            leads.setdefault((o['place_as_written'], o['surname_as_recorded']), []).append(o['row_id'])
    for (place, surname), rows in sorted(leads.items(), key=lambda kv: kv[0][0].casefold()):
        found_leads = se.place_leads(index, place, surname)
        if found_leads:
            lines.append(f'place lead for {place!r} ({surname}, {", ".join(sorted(set(rows)))}): ' + '; '.join(
                f'{n} (score {r:.2f}, {surname} held there in {h} records)' if h else f'{n} (score {r:.2f}, {surname} not held there)'
                for n, r, h in found_leads))
    return lines


def apply_plan(plan, directory):
    directory = pathlib.Path(directory)
    for name, columns in cr.COLUMNS.items():
        write_rows(directory / (name + '.csv'), columns, plan.held[name])
    write_rows(directory / 'batches.csv', cr.BATCH_COLUMNS, plan.batches)


def plan_rename(old_id, directory, district, entry, year, image_id='', page_no='', today=None):
    today = today or datetime.date.today()
    plan = Plan()
    data = load_all(directory)
    held = {name: [dict(r) for r in rows] for name, (_h, rows) in data.items()}
    found = next(((name, r) for name, rows in held.items() for r in rows if r['row_id'] == old_id), None)
    if not found:
        plan.fail(f'{old_id} is not a held row')
        return plan
    name, row = found
    if not cr.ID_PROV.fullmatch(old_id):
        plan.fail(f'{old_id} already has an entry ID')
        return plan
    row.update(registrar_district=district, entry_no=str(entry))
    if image_id:
        row['image_id'] = image_id
    if page_no:
        row['page_no'] = page_no
    row['row_id'] = f'CIV-{cr.LETTER[name]}-{slug(district)}-{year}-{int(entry):03d}'
    row['previous_row_id'] = old_id
    row['comment'] = (row['comment'] + f' Renamed from {old_id} on {today.isoformat()} when the entry was found.').strip()
    if any(r['row_id'] == row['row_id'] for rows in held.values() for r in rows if r is not row):
        plan.fail(f'{row["row_id"]} is already held')
        return plan
    plan.renamed.append((old_id, row['row_id']))
    plan.held = held
    plan.batches = cr.read(pathlib.Path(directory) / 'batches.csv')[1]
    plan.new, plan.moved = [], []
    return plan


def show(plan, places=(), surnames=(), evidence=()):
    out = []
    for line, what, missing in plan.questions:
        out.append(f'Ask the user (intake line {line}, {what}): ' + '; '.join(missing))
    out += [f'Refused: {e}' for e in plan.errors]
    if plan.ok:
        for _n, row in plan.new:
            out.append(f'New {row["row_id"]} ({row["provenance"]})')
        for _n, old, row, diffs in plan.moved:
            out.append(f'Moves up {old} to {row["row_id"]} ({row["provenance"]})' + (f'; differs: {"; ".join(diffs)}' if diffs else ''))
        for old, new in plan.renamed:
            out.append(f'Renames {old} to {new}')
        if plan.batch:
            out.append(f'Batch {plan.batch["batch_id"]}: {plan.batch["rows_added"]} rows added to {plan.batch["files"] or "no file"}')
        for place, (status, rows) in sorted(places.items()):
            out.append(f'For review, does not block: place {place!r} ({status}, {", ".join(rows)})')
        if surnames:
            out.append('For review, does not block: surnames not in a dictionary row: ' + ', '.join(surnames))
        for line in evidence:
            out.append('Local evidence, does not block: ' + line)
    return '\n'.join(out)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd')
    a = sub.add_parser('add')
    a.add_argument('intake')
    a.add_argument('--method', required=True)
    a.add_argument('--scope', required=True)
    a.add_argument('--note', default='')
    a.add_argument('--apply', action='store_true')
    a.add_argument('--dir', default=str(cr.DIR))
    r = sub.add_parser('rename')
    r.add_argument('row_id')
    r.add_argument('--district', required=True)
    r.add_argument('--entry', required=True)
    r.add_argument('--year', required=True)
    r.add_argument('--image-id', default='')
    r.add_argument('--page-no', default='')
    r.add_argument('--apply', action='store_true')
    r.add_argument('--dir', default=str(cr.DIR))
    args = ap.parse_args(argv[1:])
    if args.cmd == 'add':
        plan = plan_add(read_intake(args.intake), args.dir, args.method, args.scope, args.note)
    elif args.cmd == 'rename':
        plan = plan_rename(args.row_id, args.dir, args.district, args.entry, args.year, args.image_id, args.page_no)
    else:
        print(__doc__)
        return 2
    places, surnames, evidence = {}, [], []
    if plan.ok:
        with tempfile.TemporaryDirectory() as tmp:
            problems = stage(plan, args.dir, tmp)
            if problems:
                plan.ok = False
                plan.errors += problems
            elif args.cmd == 'add':
                places, surnames, evidence = review_places(plan, tmp, with_evidence=True)
    print(show(plan, places, surnames, evidence))
    if not plan.ok:
        print('Nothing written.')
        return 1
    if not args.apply:
        print('Dry run. Nothing written. Add --apply to write.')
        return 0
    apply_plan(plan, args.dir)
    try:
        from tools import civil_observations as co
    except ImportError:
        import civil_observations as co
    co.build()
    print('Written, and the derived files rebuilt.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
