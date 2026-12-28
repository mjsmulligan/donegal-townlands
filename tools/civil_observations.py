"""Stage 2 of the civil records (WP24): the derived observation file.

The source files in data/source/civil_records are kept as written (tools/civil_records.py). This module reads them and derives,
without touching them:

  obs_id         civil:<row_id>:<role>, so reprocessing gives the same ID. A renamed row (a provisional ID that gained
                 its entry number) gives a new obs_id, and previous_obs_id carries the old one so a link made to it
                 can follow (DATA_ARCHITECTURE.md 5.2: reproduce the ID or fail loudly, never renumber silently).
  date_iso       the date as written, as an ISO date, year and month, or year (date_precision says which)
  surname family the recorded surname looked up in data/reference/surname_variants.csv. family_status is listed
                 or none. The surname as recorded is always kept.
  townland       the place as written, resolved against Logainm (data/processed/places/places.csv): `exact` when the
                 spelling is a townland's name, `alias` through data/reference/place_aliases.csv (tools/place_match.py),
                 otherwise `unmatched` or `ambiguous`. Nothing is guessed.

One row is one person named in one entry, in one role: birth (child, father, mother), marriage (groom, bride,
groom_father, bride_father), death (deceased, informant). Observations of different rows are never linked here;
civil records are a stage 1 source and need no linking.

Commands (from the repo root):
    python tools/civil_observations.py build    write data/processed/civil_records/ (regenerated, never edited)
    python tools/civil_observations.py check    fail if the committed files differ from a fresh build
"""
import csv
import difflib
import pathlib
import re
import sys

try:
    from tools import civil_dates as cd, civil_records as cr, place_match as pm, variants_reference as vr
except ImportError:                  # run as a script from tools/
    import civil_dates as cd
    import civil_records as cr
    import variants_reference as vr
    import place_match as pm

ROOT = cr.ROOT
parse_date, day_from_words, is_month = cd.parse_date, cd.day_from_words, cd.is_month
OUT_DIR = ROOT / 'data' / 'processed' / 'civil_records'
OBSERVATIONS = OUT_DIR / 'observations.csv'
PLACE_REVIEW = OUT_DIR / 'place_review.csv'
SURNAME_REVIEW = OUT_DIR / 'surname_review.csv'
QUESTIONS = ROOT / 'data' / 'reference' / 'civil_research_questions.csv'
PLACES = pm.PLACES
BATCH_SURNAMES = ROOT / 'data' / 'reference' / 'civil_batch_surnames.csv'

FIELDS = ['obs_id', 'previous_obs_id', 'row_id', 'record_type', 'role', 'provenance', 'batch_id',
          'name_as_written', 'forename', 'surname_as_recorded', 'surname_basis', 'other_surname_as_recorded',
          'family_id', 'family_label', 'family_status',
          'event_date_as_written', 'event_date_iso', 'date_precision', 'event_year',
          'place_as_written', 'place_role', 'logainm_id', 'townland', 'place_status',
          'age_as_written', 'relationship_as_written', 'note', 'source_comment']
BATCH_SURNAME_FIELDS = ['batch_id', 'surname', 'basis']
REVIEW_FIELDS = ['place_as_written', 'place_status', 'count', 'rows', 'suggestion']
SURNAME_REVIEW_FIELDS = ['surname_as_recorded', 'family_status', 'family_label', 'count', 'rows']
QUESTION_FIELDS = ['row_id', 'role', 'question', 'status', 'authority', 'added']
QUESTION_STATUSES = ('open', 'resolved')
QUESTION_ROLES = ('', 'child', 'deceased', 'groom', 'bride')

PREFIXES = ('mc', 'mac', 'o', 'de', 'fitz')


# ---------------------------------------------------------------- names

def split_name(name):
    """(forename, surname, other_surname) as recorded. The surname is the last word, joined to a leading Mc, Mac or O
    written apart ('Mc Cadden'). 'Mary Gaitins formerly McAna' gives the surname before 'formerly' and the one after
    as the other surname. A name of one word has a forename and no surname: none is assumed."""
    name = re.sub(r'\s+', ' ', (name or '').replace('×', ' ')).strip()
    if not name or name.upper() in ('N/A', 'NA'):
        return '', '', ''
    name = re.sub(r'[\s,]*\(?\b(deceased|dec[a-z]*d|dead|living|alive)\b\.?\)?$', '', name, flags=re.I).strip()
    other = ''
    m = re.search(r'\s+formerly\s+(.+)$', name, re.I)
    if m:
        name, other = name[:m.start()].strip(), split_name(m.group(1))[1] or m.group(1).strip()
    words = name.split(' ')
    if len(words) == 1:
        return words[0], '', other
    take = 2 if len(words) >= 3 and words[-2].lower().rstrip("'") in PREFIXES else 1
    return ' '.join(words[:-take]), ' '.join(words[-take:]), other


# ---------------------------------------------------------------- reference files

def read_csv(path):
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def batch_surnames():
    return {r['batch_id']: r for r in read_csv(BATCH_SURNAMES)}


def family_of(surname, rows):
    """(family_id, label, status) for a recorded surname: `listed` when a dictionary row holds the spelling,
    otherwise `none`."""
    k = vr.key(surname)
    if not k:
        return '', '', ''
    for r in rows:
        if k in {vr.key(s) for s in r['spellings']}:
            return r['family_id'], r['label'], 'listed'
    return '', '', 'none'


# ---------------------------------------------------------------- observations

ROLES = {
    'births': [('child', 'child_name'), ('father', 'father_name'), ('mother', 'mother_name')],
    'marriages': [('groom', 'groom_name'), ('bride', 'bride_name'), ('groom_father', 'groom_father_name'),
                  ('bride_father', 'bride_father_name')],
    'deaths': [('deceased', 'name'), ('informant', 'informant')],
}
EVENT = {'births': ('date_born', 'place_born', 'born'), 'marriages': ('date_married', None, 'residence'),
         'deaths': ('date_died', 'place_died', 'died')}


# A civil entry that gives only "Donegal" as a place means the town, not the townland of the same name (decided by the
# user on 2026-12-28). "Townland, Donegal" still resolves to the townland named first.
DONEGAL_TOWN = ('1414072', 'Donegal Town')
BARE_TOWN = {pm.key('Donegal'), pm.key('Donegal Town')}


def observations(directory=None, places=None, alias_rows=None, family_rows=None, defaults=None):
    """Every observation, as dicts keyed by FIELDS, in file then row order. Reads files and writes none."""
    data = cr.load(directory or cr.DIR)
    held = pm.townlands() if places is None else places
    alias_rows = pm.aliases() if alias_rows is None else alias_rows
    family_rows = vr.load() if family_rows is None else family_rows
    defaults = batch_surnames() if defaults is None else defaults
    out = []
    for kind, rows in ((k, data[k]) for k in cr.COLUMNS):
        date_field, place_field, place_role = EVENT[kind]
        for r in rows:
            iso, precision = parse_date(r.get(date_field))
            year = int(iso[:4]) if iso else (cr.year_in(r.get(date_field)) or '')
            names = {role: r.get(col, '') for role, col in ROLES[kind]}
            child_surname = '' if r.get('provenance', '').startswith('image_') else split_name(names.get('child', ''))[1]
            for role, col in ROLES[kind]:
                name = (r.get(col) or '').strip()
                if not name:
                    continue
                fore, sur, other = split_name(name)
                if kind == 'births' and role == 'child' and r.get('provenance', '').startswith('image_'):
                    father = (r.get('father_name') or '').split()
                    if not father or name.split()[-1] != father[-1]:
                        fore, sur, other = name, '', ''      # no father's surname was added, so the cell is a forename only
                basis, note = ('recorded' if sur else ''), ''
                if name.upper() in ('N/A', 'NA'):
                    basis, note = '', 'The study gives N/A.'
                elif not sur and fore:
                    d = defaults.get(r.get('batch_id', ''))
                    if kind == 'births' and role == 'father' and child_surname:
                        sur, basis = child_surname, 'child'
                        note = 'Surname taken from the child, as the study gives the father by forename alone.'
                    elif d and kind == 'marriages':
                        sur, basis = d['surname'], 'study_heading'
                        note = d['basis']
                fam = family_of(sur, family_rows)
                if kind == 'marriages':
                    place = (r.get(role + '_residence') or '') if role in ('groom', 'bride') else ''
                elif kind == 'births':
                    place = r.get(place_field, '')
                elif role == 'informant':
                    place = r.get('informant_residence', '')
                else:
                    place = r.get(place_field, '')
                pr = place_role if role in ('groom', 'bride') or kind != 'marriages' else ''
                if kind == 'deaths' and role == 'informant':
                    pr = 'residence'
                if pm.key(place) in BARE_TOWN:
                    lid, town, pstatus = *DONEGAL_TOWN, 'alias'
                else:
                    lid, town, pstatus = pm.resolve(place, held, alias_rows, first_segment=True)
                prev = (r.get('previous_row_id') or '').strip()
                out.append({
                    'obs_id': f"civil:{r['row_id']}:{role}", 'previous_obs_id': f'civil:{prev}:{role}' if prev else '',
                    'row_id': r['row_id'], 'record_type': r['record_type'], 'role': role,
                    'provenance': r['provenance'], 'batch_id': r['batch_id'],
                    'name_as_written': name, 'forename': fore, 'surname_as_recorded': sur, 'surname_basis': basis,
                    'other_surname_as_recorded': other,
                    'family_id': fam[0], 'family_label': fam[1], 'family_status': fam[2],
                    'event_date_as_written': r.get(date_field, ''), 'event_date_iso': iso, 'date_precision': precision,
                    'event_year': year,
                    'place_as_written': place, 'place_role': pr if place else '',
                    'logainm_id': lid, 'townland': town, 'place_status': pstatus,
                    'age_as_written': r.get('age', '') if role == 'deceased' else '',
                    'relationship_as_written': r.get('informant_qualification', '') if role == 'informant' else '',
                    'note': note, 'source_comment': r.get('comment', ''),
                })
    return out


def place_review(obs, alias_rows=None, held=None):
    """One row for each place as written that is not an exact townland match, with a suggestion where a held
    townland's name is close. A suggestion is a lead for the user, never applied."""
    held = pm.townlands() if held is None else held
    names = {k: v[0][1] for k, v in held.items()}
    groups = {}
    for o in obs:
        if o['place_as_written'] and o['place_status'] != 'exact':
            g = groups.setdefault((o['place_as_written'], o['place_status']), set())
            g.add(o['row_id'])
    out = []
    for (place, status), ids in sorted(groups.items(), key=lambda kv: kv[0][0].casefold()):
        close = difflib.get_close_matches(pm.key(place), list(names), n=1, cutoff=0.8)
        out.append({'place_as_written': place, 'place_status': status, 'count': len(ids),
                    'rows': ' '.join(sorted(ids)[:6]) + (' ...' if len(ids) > 6 else ''),
                    'suggestion': names[close[0]] if close and status == 'unmatched' else ''})
    return out


def surname_review(obs):
    """One row for each surname as recorded that no dictionary row holds, for the user."""
    groups = {}
    for o in obs:
        if o['surname_as_recorded'] and o['family_status'] != 'listed':
            key = (o['surname_as_recorded'], o['family_status'], o['family_label'])
            groups.setdefault(key, set()).add(o['row_id'])
    return [{'surname_as_recorded': s, 'family_status': st, 'family_label': label, 'count': len(ids),
             'rows': ' '.join(sorted(ids)[:6]) + (' ...' if len(ids) > 6 else '')}
            for (s, st, label), ids in sorted(groups.items(), key=lambda kv: (kv[0][0].casefold(), kv[0]))]


def derived(obs):
    """(path, fields, rows) of every derived file."""
    return ((OBSERVATIONS, FIELDS, obs), (PLACE_REVIEW, REVIEW_FIELDS, place_review(obs)),
            (SURNAME_REVIEW, SURNAME_REVIEW_FIELDS, surname_review(obs)))


def research_questions():
    """{(row_id, role): question} for the open research questions. A blank role covers every party of the row."""
    return {(r['row_id'], r['role']): r['question'] for r in read_csv(QUESTIONS) if r['status'] == 'open'}


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as h:
        w = csv.DictWriter(h, fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def render(fields, rows):
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fields, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def build():
    obs = observations()
    for path, fields, rows in derived(obs):
        write_csv(path, fields, rows)
    return obs


def check_questions(path=None, row_ids=None):
    """Problems with civil_research_questions.csv, the specific open questions about where a record places a person."""
    path = pathlib.Path(path or QUESTIONS)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        header = next(csv.reader(h), [])
    if header != QUESTION_FIELDS:
        return [f'civil_research_questions.csv header is {header}, expected {QUESTION_FIELDS}']
    if row_ids is None:
        data = cr.load()
        row_ids = {r['row_id'] for k in cr.COLUMNS for r in data[k]}
    errors = []
    for i, r in enumerate(read_csv(path), 2):
        where = f'civil_research_questions.csv line {i} ({r["row_id"]})'
        if r['row_id'] not in row_ids:
            errors.append(where + ': row_id is not a held civil record')
        if r['role'] not in QUESTION_ROLES:
            errors.append(where + ': role must be blank, child, deceased, groom or bride')
        if r['status'] not in QUESTION_STATUSES:
            errors.append(where + ': status must be open or resolved')
        for field in ('question', 'authority'):
            if not r[field].strip():
                errors.append(where + ': needs ' + field)
    return errors


def check_reference():
    """Problems with the reference files."""
    errors = check_questions()
    errors += pm.check()
    if BATCH_SURNAMES.is_file():
        with BATCH_SURNAMES.open(encoding='utf-8-sig', newline='') as h:
            header = next(csv.reader(h), [])
        if header != BATCH_SURNAME_FIELDS:
            errors.append(f'civil_batch_surnames.csv header is {header}, expected {BATCH_SURNAME_FIELDS}')
        batches = {b['batch_id'] for b in cr.load()['batches']}
        for r in read_csv(BATCH_SURNAMES):
            if r['batch_id'] not in batches:
                errors.append(f'civil_batch_surnames.csv: {r["batch_id"]} is not in batches.csv')
    return errors


def check_repo():
    """The committed derived files must equal a fresh build, so nobody has edited or left them out of date."""
    errors = check_reference()
    if errors:
        return errors
    obs = observations()
    for path, fields, rows in derived(obs):
        rel = path.relative_to(ROOT)
        if not path.is_file():
            if cr.DIR.is_dir() and any((cr.DIR / (n + '.csv')).is_file() for n in cr.COLUMNS):
                errors.append(f'{rel} is missing; run python tools/civil_observations.py build')
        elif path.read_text(encoding='utf-8') != render(fields, rows):
            errors.append(f'{rel} is out of date or was edited by hand; run python tools/civil_observations.py build')
    return errors


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd == 'build':
        obs = build()
        by = {}
        for o in obs:
            by[o['place_status'] or 'no place'] = by.get(o['place_status'] or 'no place', 0) + 1
        print(f'{len(obs)} observations written to {OBSERVATIONS.relative_to(ROOT)}; places: ' +
              ', '.join(f'{k} {v}' for k, v in sorted(by.items())))
        return 0
    if cmd == 'check':
        problems = check_repo()
        print('\n'.join(problems) or 'civil observations: ok')
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
