"""Stage 2 of the civil records (WP24): the derived observation file.

The source files in data/source/civil_records are kept as written (SCHEMA.md). This module reads them and derives,
without touching them:

  obs_id         civil:<row_id>:<role>, so reprocessing gives the same ID. A renamed row (a provisional ID that gained
                 its entry number) gives a new obs_id, and previous_obs_id carries the old one so a link made to it
                 can follow (DATA_ARCHITECTURE.md 5.2: reproduce the ID or fail loudly, never renumber silently).
  date_iso       the date as written, as an ISO date, year and month, or year (date_precision says which)
  surname family the recorded surname looked up in data/reference/surname_variants.csv. family_status is verified,
                 proposed (a lead, which changes nothing on a page) or none. The surname as recorded is always kept.
  townland       the place as written, resolved against Logainm (data/processed/places/places.csv): `exact` when the
                 spelling is a townland's name, `alias_verified` or `alias_proposed` through
                 data/reference/civil_place_aliases.csv, otherwise `unmatched` or `ambiguous`. Nothing is guessed.
  public         whether the 100/75/50 rule (CLAUDE.md) lets the observation be published

One row is one person named in one entry, in one role: birth (child, father, mother), marriage (groom, bride,
groom_father, bride_father), death (deceased, informant). Observations of different rows are never linked here;
civil records are a stage 1 source and need no linking.

Commands (from the repo root):
    python tools/civil_observations.py build    write data/processed/civil_records/ (regenerated, never edited)
    python tools/civil_observations.py check    fail if the committed files differ from a fresh build
"""
import csv
import datetime
import difflib
import pathlib
import re
import sys

try:
    from tools import civil_records as cr, variants_reference as vr
except ImportError:                  # run as a script from tools/
    import civil_records as cr
    import variants_reference as vr

ROOT = cr.ROOT
OUT_DIR = ROOT / 'data' / 'processed' / 'civil_records'
OBSERVATIONS = OUT_DIR / 'observations.csv'
PLACE_REVIEW = OUT_DIR / 'place_review.csv'
PLACES = ROOT / 'data' / 'processed' / 'places' / 'places.csv'
ALIASES = ROOT / 'data' / 'reference' / 'civil_place_aliases.csv'
BATCH_SURNAMES = ROOT / 'data' / 'reference' / 'civil_batch_surnames.csv'

FIELDS = ['obs_id', 'previous_obs_id', 'row_id', 'record_type', 'role', 'provenance', 'batch_id',
          'name_as_written', 'forename', 'surname_as_recorded', 'surname_basis', 'other_surname_as_recorded',
          'family_id', 'family_label', 'family_status',
          'event_date_as_written', 'event_date_iso', 'date_precision', 'event_year',
          'place_as_written', 'place_role', 'logainm_id', 'townland', 'place_status',
          'age_as_written', 'relationship_as_written', 'public', 'note']
ALIAS_FIELDS = ['alias', 'logainm_id', 'townland', 'status', 'authority', 'basis', 'added', 'notes']
BATCH_SURNAME_FIELDS = ['batch_id', 'surname', 'basis']
REVIEW_FIELDS = ['place_as_written', 'place_status', 'count', 'rows', 'suggestion']
ALIAS_STATUSES = ('verified', 'proposed', 'rejected')

MONTHS = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10,
          'nov': 11, 'dec': 12}
ONES = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8, 'ninth': 9,
        'tenth': 10, 'eleventh': 11, 'twelfth': 12, 'thirteenth': 13, 'fourteenth': 14, 'fifteenth': 15,
        'sixteenth': 16, 'seventeenth': 17, 'eighteenth': 18, 'nineteenth': 19, 'twentieth': 20, 'thirtieth': 30}
TENS = {'twenty': 20, 'thirty': 30}
PREFIXES = ('mc', 'mac', 'o', 'de', 'fitz')


# ---------------------------------------------------------------- dates

def day_from_words(words):
    """'Twenty first' -> 21, 'Fourth' -> 4, 'Thirtieth' -> 30; None when it is not a day in words."""
    words = [w.lower().strip('.,') for w in words]
    if len(words) == 1 and words[0] in ONES:
        return ONES[words[0]]
    if len(words) == 2 and words[0] in TENS and words[1] in ONES and ONES[words[1]] < 10:
        return TENS[words[0]] + ONES[words[1]]
    return None


def is_month(token):
    """A month written in full or short ('February', 'Feb', 'Sept'). A day in words never starts like one."""
    t = token.lower()
    return token.isalpha() and len(t) >= 3 and t[:3] in MONTHS and t not in ONES and t not in TENS


def parse_date(text):
    """(iso, precision) for a date as written. '16th February 1878' and '20 Sept 1879' are days, 'Twenty first
    August 1918' is read from the words, 'Feb 1878' is a month and '1867' a year. Anything else is ('', 'none'):
    a date the clerk or the study left unclear is not guessed."""
    text = (text or '').strip()
    if not text:
        return '', 'none'
    if re.fullmatch(r'\d{4}', text):
        return text, 'year'
    tokens = re.findall(r"[A-Za-z]+|\d+", text)
    year = next((int(t) for t in tokens if re.fullmatch(r'\d{4}', t)), None)
    month = next((MONTHS[t[:3].lower()] for t in tokens if is_month(t)), None)
    if year is None or month is None:
        return '', 'none'
    before = []
    for t in tokens:
        if is_month(t):
            break
        before.append(t)
    day = None
    nums = [t for t in before if t.isdigit()]
    if nums and len(nums[0]) <= 2:
        day = int(nums[0])
    else:
        words = [t for t in before if t.isalpha() and t.lower() not in ('st', 'nd', 'rd', 'th')]
        day = day_from_words(words)
    try:
        if day:
            return datetime.date(year, month, day).isoformat(), 'day'
    except ValueError:
        return '', 'none'
    return f'{year:04d}-{month:02d}', 'month'


# ---------------------------------------------------------------- names

def split_name(name):
    """(forename, surname, other_surname) as recorded. The surname is the last word, joined to a leading Mc, Mac or O
    written apart ('Mc Cadden'). 'Mary Gaitins formerly McAna' gives the surname before 'formerly' and the one after
    as the other surname. A name of one word has a forename and no surname: none is assumed."""
    name = re.sub(r'\s+', ' ', (name or '').replace('×', ' ')).strip()
    if not name or name.upper() in ('N/A', 'NA'):
        return '', '', ''
    name = re.sub(r'[\s,]*\(?\b(deceased|dec[a-z]*d|dead)\b\.?\)?$', '', name, flags=re.I).strip()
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


def place_key(text):
    return re.sub(r'[^a-z]', '', (text or '').casefold())


def townlands():
    """{place key: [(logainm_id, name_en)]} for every Logainm townland held."""
    out = {}
    for r in read_csv(PLACES):
        if r.get('place_type') == 'townland':
            out.setdefault(place_key(r['name_en']), []).append((r['logainm_id'], r['name_en']))
    return out


def aliases():
    """{place key: alias row}. A rejected row is kept so that it is never proposed again."""
    return {place_key(r['alias']): r for r in read_csv(ALIASES)}


def batch_surnames():
    return {r['batch_id']: r for r in read_csv(BATCH_SURNAMES)}


def resolve_place(text, held, alias_rows):
    """(logainm_id, townland, status) for a place as written. exact, alias_verified, alias_proposed, ambiguous, unmatched,
    or ('', '', '') when nothing is written."""
    if not (text or '').strip():
        return '', '', ''
    key = place_key(text)
    hits = held.get(key, [])
    if len(hits) == 1:
        return hits[0][0], hits[0][1], 'exact'
    if len(hits) > 1:
        return '', '', 'ambiguous'
    a = alias_rows.get(key)
    if a and a['status'] == 'verified':
        return a['logainm_id'], a['townland'], 'alias_verified'
    if a and a['status'] == 'proposed':
        return a['logainm_id'], a['townland'], 'alias_proposed'
    return '', '', 'unmatched'


def family_of(surname, rows):
    """(family_id, label, status) for a recorded surname: the verified row holding the spelling, else a proposed
    row, else nothing. A rejected row is ignored."""
    k = vr.key(surname)
    if not k:
        return '', '', ''
    found = [r for r in rows if r['status'] in ('verified', 'proposed') and k in {vr.key(s) for s in r['spellings']}]
    found.sort(key=lambda r: r['status'] != 'verified')
    if not found:
        return '', '', 'none'
    return found[0]['family_id'], found[0]['label'], found[0]['status']


# ---------------------------------------------------------------- observations

ROLES = {
    'births': [('child', 'child_name'), ('father', 'father_name'), ('mother', 'mother_name')],
    'marriages': [('groom', 'groom_name'), ('bride', 'bride_name'), ('groom_father', 'groom_father_name'),
                  ('bride_father', 'bride_father_name')],
    'deaths': [('deceased', 'name'), ('informant', 'informant')],
}
EVENT = {'births': ('date_born', 'place_born', 'born'), 'marriages': ('date_married', None, 'residence'),
         'deaths': ('date_died', 'place_died', 'died')}


def observations(directory=None, today=None, places=None, alias_rows=None, family_rows=None, defaults=None):
    """Every observation, as dicts keyed by FIELDS, in file then row order. Reads files and writes none."""
    today = today or datetime.date.today()
    data = cr.load(directory or cr.DIR)
    held = townlands() if places is None else places
    alias_rows = aliases() if alias_rows is None else alias_rows
    family_rows = vr.load() if family_rows is None else family_rows
    defaults = batch_surnames() if defaults is None else defaults
    out = []
    for kind, rows in ((k, data[k]) for k in cr.COLUMNS):
        date_field, place_field, place_role = EVENT[kind]
        for r in rows:
            iso, precision = parse_date(r.get(date_field))
            year = int(iso[:4]) if iso else (cr.year_in(r.get(date_field)) or '')
            public = bool(year) and today.year - int(year) >= cr.LIMIT[kind]
            names = {role: r.get(col, '') for role, col in ROLES[kind]}
            child_surname = split_name(names.get('child', ''))[1]
            for role, col in ROLES[kind]:
                name = (r.get(col) or '').strip()
                if not name:
                    continue
                fore, sur, other = split_name(name)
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
                lid, town, pstatus = resolve_place(place, held, alias_rows)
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
                    'public': 'yes' if public else 'no', 'note': note,
                })
    return out


def place_review(obs, alias_rows=None, held=None):
    """One row for each place as written that is not an exact townland match, with a suggestion where a held
    townland's name is close. A suggestion is a lead for the user, never applied."""
    held = townlands() if held is None else held
    names = {k: v[0][1] for k, v in held.items()}
    groups = {}
    for o in obs:
        if o['place_as_written'] and o['place_status'] != 'exact':
            g = groups.setdefault((o['place_as_written'], o['place_status']), set())
            g.add(o['row_id'])
    out = []
    for (place, status), ids in sorted(groups.items(), key=lambda kv: kv[0][0].casefold()):
        close = difflib.get_close_matches(place_key(place), list(names), n=1, cutoff=0.8)
        out.append({'place_as_written': place, 'place_status': status, 'count': len(ids),
                    'rows': ' '.join(sorted(ids)[:6]) + (' ...' if len(ids) > 6 else ''),
                    'suggestion': names[close[0]] if close and status == 'unmatched' else ''})
    return out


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
    write_csv(OBSERVATIONS, FIELDS, obs)
    write_csv(PLACE_REVIEW, REVIEW_FIELDS, place_review(obs))
    return obs


def check_reference():
    """Problems with the two reference files."""
    errors = []
    ids = {r['logainm_id'] for r in read_csv(PLACES)}
    if ALIASES.is_file():
        with ALIASES.open(encoding='utf-8-sig', newline='') as h:
            header = next(csv.reader(h), [])
        if header != ALIAS_FIELDS:
            errors.append(f'civil_place_aliases.csv header is {header}, expected {ALIAS_FIELDS}')
        seen = set()
        held = townlands()
        for i, r in enumerate(read_csv(ALIASES), 2):
            where = f'civil_place_aliases.csv line {i} ({r.get("alias")})'
            k = place_key(r['alias'])
            if k in seen:
                errors.append(where + ': alias repeats')
            seen.add(k)
            if r['status'] not in ALIAS_STATUSES:
                errors.append(where + ': status must be one of ' + ', '.join(ALIAS_STATUSES))
            if r['logainm_id'] not in ids:
                errors.append(where + ': logainm_id is not in places.csv')
            if r['status'] == 'verified':
                for f in ('authority', 'basis'):
                    if not r.get(f, '').strip():
                        errors.append(where + ': a verified row needs ' + f)
            if k in held:
                errors.append(where + ': the alias is already the exact name of a townland')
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
    for path, fields, rows in ((OBSERVATIONS, FIELDS, obs), (PLACE_REVIEW, REVIEW_FIELDS, place_review(obs))):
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
