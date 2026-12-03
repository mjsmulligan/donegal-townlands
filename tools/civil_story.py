"""Civil events for the townland story (WP24, docs/TOWNLAND_STORY_SPEC.md, decision D5).

Reads the derived observations (tools/civil_observations.py) and gives the story one event for each birth, marriage
or death that places a named person at a townland. Not run on its own; it reads files and writes nothing.

Who the event is about:
  birth      the child, in the family of the child's surname
  death      the person who died
  marriage   each party whose residence is this townland, in that party's family

How sure the place is (D5). Provenance (study note, site, image) plays no part:
  stated     the place is a townland's own name or a verified alias, and no research question is open on it. The
             beat is told plainly. A marriage's place is held as the residence of the party it is recorded for.
  possible   a specific question is unresolved: the place matches only through a proposed alias (an unverified
             spelling), or an open row of data/reference/civil_research_questions.csv names the record. The beat says
             "possibly", once. A source comment that explains an interpretation does not by itself cause this.

Nothing here is linked across records: each event stands on its own, as a stage 1 source does. A family is a surname
as recorded, grouped only through verified rows of the dictionary; a proposed row changes nothing here. The event's
`family_key` is the surname as recorded, in the dictionary's key form, and the story matches it to a thread.

Privacy (CLAUDE.md, 100/75/50): a birth is told only from its 100th anniversary, a marriage its 75th, a death its 50th
(tools/civil_dates.py).
"""
import datetime
import functools
import json
import pathlib

try:
    from tools import civil_dates as cd, civil_observations as co, civil_records as cr, events as bt, variants_reference as vr
except ImportError:                  # run from the tools folder
    import civil_dates as cd
    import civil_observations as co
    import civil_records as cr
    import events as bt
    import variants_reference as vr

ROOT = cr.ROOT
SUBJECT = {'birth': ('child',), 'death': ('deceased',), 'marriage': ('groom', 'bride')}
SOURCE_URL = 'https://civilrecords.irishgenealogy.ie/'
SOURCE_LABEL = {
    'study_note': 'Civil registration of births, marriages and deaths, from earlier research notes',
    'site_transcript': 'Civil registration of births, marriages and deaths, from the irishgenealogy.ie index',
    'image_read': 'Civil registration of births, marriages and deaths, from the register image',
    'image_checked': 'Civil registration of births, marriages and deaths, from the register image',
}
PLACE_STATUS_STATED = ('exact', 'alias_verified')
NONE_WORDS = ('', 'n/a', 'na', 'none')


@functools.lru_cache(maxsize=1)
def _observations():
    return co.observations()


@functools.lru_cache(maxsize=1)
def _marriage_rows():
    return {r['row_id']: r for r in cr.read(cr.DIR / 'marriages.csv')[1]}


def clear_cache():
    _observations.cache_clear()
    _marriage_rows.cache_clear()


def marriage_transcript(row_id):
    """A marriage entry as written, for the transcription panel of a family beat: the entry's own words in the register's
    order, no image (the reuse terms of the register images are not clear, so none is shown, 2026-11-30). None when
    the row has only a study note's few columns."""
    r = _marriage_rows().get(row_id)
    if not r or r.get('provenance') not in ('image_read', 'image_checked', 'site_transcript') or not r.get('entry_no'):
        return None

    def party(side, name):
        bits = [r[f'{side}_name'], f"age {r[f'{side}_age']}" if r[f'{side}_age'] else '', r[f'{side}_condition'],
                r[f'{side}_rank'], r[f'{side}_residence']]
        return ', '.join(b for b in bits if b)

    def father(side):
        bits = [r[f'{side}_father_name'], r[f'{side}_father_rank']]
        return ', '.join(b for b in bits if b)

    year = cr.year_in(r['date_married'])
    pairs = [('Married', r['date_married']), ('Chapel', r['church']), ('Groom', party('groom', 'groom')),
             ("Groom's father", father('groom')), ('Bride', party('bride', 'bride')), ("Bride's father", father('bride')),
             ('Married by', r['minister']),
             ('Witnesses', ' and '.join(w for w in (r['witness_1'], r['witness_2']) if w))]
    where = ', '.join(x for x in (r['registrar_district'] and f"{r['registrar_district']} district", year and str(year)) if x)
    return {'title': f"Marriage register, {where}, entry {r['entry_no']}", 'refhead': 'Entry', 'renthead': '',
            'rows': [{'ref': a, 'name': b, 'rent': '', 'note': ''} for a, b in pairs if b],
            'credit': 'Transcribed as written from the register entry; spellings are the clerk\'s. Civil Records, irishgenealogy.ie.'}


def logainm_id(name):
    path = ROOT / 'townlands' / name / 'place.json'
    if path.is_file():
        return str(json.loads(path.read_text(encoding='utf-8')).get('logainm_id', ''))
    return ''


def _name(o):
    """Forename and the surname as recorded (or as the study gives it), as one name."""
    forename = (o.get('forename') or '').strip()
    surname = (o.get('surname_as_recorded') or '').strip()
    if not forename and not surname:
        return (o.get('name_as_written') or '').strip()
    full = (o.get('name_as_written') or '').strip()
    return full if surname and surname.casefold() in full.casefold() else ' '.join(x for x in (forename, surname) if x)


def _real(name):
    return name if name.strip().casefold() not in NONE_WORDS else ''


def _date(o):
    """(date dict, sort, precise) for the event, or None when the date cannot be placed."""
    iso, precision = o.get('event_date_iso', ''), o.get('date_precision', '')
    if precision == 'day':
        d = datetime.date.fromisoformat(iso)
        return {'kind': 'exact', 'label': bt.long_date(d), 'iso': iso}, iso, True
    if precision == 'month':
        y, m = iso.split('-')
        return {'kind': 'month', 'label': f'{bt.MONTH_NAMES[int(m) - 1]} {y}', 'iso': iso}, iso + '-01', False
    if precision == 'year' and iso.isdigit():
        return {'kind': 'year', 'label': iso, 'iso': iso}, iso + '-01-01', False
    return None


def _age(text):
    t = (text or '').strip()
    if not t or t == '0':          # a 0 is not told as an age
        return ''
    return t if t.isdigit() else ''


def events_for(name, today=None, observations=None, questions=None):
    """The civil events of the townland `name` (its folder name), in time order. A person under the privacy rule is
    left out. Each event has `civil`, the data its beat is told from."""
    today = today or datetime.date.today()
    lid = logainm_id(name)
    if not lid:
        return []
    rows = {}
    for o in (observations if observations is not None else _observations()):
        rows.setdefault(o['row_id'], {})[o['role']] = o
    questions = co.research_questions() if questions is None else questions
    out = []
    for row_id, roles in rows.items():
        kind = next(iter(roles.values()))['record_type']
        for role in SUBJECT.get(kind, ()):
            o = roles.get(role)
            if not o or o.get('logainm_id') != lid or o.get('public') != 'yes':
                continue
            when = _date(o)
            if not when:
                continue
            date, sort, precise = when
            if not cd.eligible(o.get('event_date_as_written') or o.get('event_date_iso'), kind + 's', today):
                continue
            surname = (o.get('surname_as_recorded') or '').strip()
            if not surname:
                continue
            question = questions.get((row_id, role)) or questions.get((row_id, ''))
            stated = o['place_status'] in PLACE_STATUS_STATED and not question
            subject = _name(o)
            civil = {'kind': kind, 'row_id': row_id, 'role': role, 'subject': subject, 'forename': o.get('forename', ''),
                     'family_key': vr.key(surname), 'surname': surname, 'date_label': date['label'], 'precise': precise,
                     'day_month': date['label'].rsplit(' ', 1)[0] if precise else '', 'year': int(sort[:4]),
                     'doubt': not stated, 'place_status': o['place_status'], 'question': question or ''}
            if kind == 'birth':
                civil['father'] = _real(_name(roles['father'])) if 'father' in roles else ''
                civil['mother'] = _real(_name(roles['mother'])) if 'mother' in roles else ''
                title = 'Birth of ' + subject
                parts = [f'{subject} was born on {date["label"]}.' if precise else f'{subject} was born in {date["label"]}.']
                if civil['father'] and civil['mother']:
                    parts.append(f'{civil["father"]} and {civil["mother"]} were the parents.')
                elif civil['father'] or civil['mother']:
                    parts.append(f'{civil["father"] or civil["mother"]} was the {"father" if civil["father"] else "mother"}.')
            elif kind == 'death':
                civil['age'] = _age(o.get('age_as_written'))
                title = 'Death of ' + subject
                parts = [f'{subject} died on {date["label"]}' if precise else f'{subject} died in {date["label"]}']
                parts[0] += (f', aged {civil["age"]}.' if civil['age'] else '.')
            else:
                other = roles.get('bride' if role == 'groom' else 'groom')
                civil['spouse'] = _real(_name(other)) if other else ''
                title = 'Marriage of ' + subject + (' and ' + civil['spouse'] if civil['spouse'] else '')
                parts = [(f'{subject} married {civil["spouse"]} on {date["label"]}.' if civil['spouse'] else f'{subject} married on {date["label"]}.')
                         if precise else f'{subject} married in {date["label"]}.']
            if question:
                basis = 'civil_place_question'
            elif civil['doubt']:
                basis = 'civil_place_alias_proposed'
            else:
                basis = 'civil_residence' if kind == 'marriage' else 'civil_place'
            label = {'civil_place': 'The place is given in the record.',
                     'civil_residence': "The place is held as this party's residence.",
                     'civil_place_question': 'Open research question: ' + (question or ''),
                     'civil_place_alias_proposed': 'The place is spelt differently from the townland, and the spelling is not yet verified.'}[basis]
            out.append({
                'id': f'{name.lower()}:civil:{row_id}:{role}', 'type': 'civil', 'milestone': False,
                'date': date, 'sort': sort, 'approximate_sort': not precise,
                'title': title, 'text': ' '.join(parts),
                'people': [{'name': subject, 'role': role if kind != 'birth' else 'child'}], 'media': [],
                'association': {'basis': basis, 'label': label},
                'source': {'label': SOURCE_LABEL.get(o['provenance'], SOURCE_LABEL['study_note']), 'url': SOURCE_URL,
                           'reference': row_id},
                'civil': civil,
            })
    return sorted(out, key=lambda e: (e['sort'], e['id']))


def attach(threads, civil_events):
    """Give each family thread the civil events of its surname. Returns (attached, left): the events that joined a
    thread, and the (id, reason) of those with no family to tell them in. Every family thread takes its civil events,
    whether it is told by the records alone or has a caption the user wrote: a civil beat is a record, set beside the
    family's own beats and never written into the user's caption (DECISIONS.md, 2026-11-30)."""
    by_key = {}
    for t in threads:
        if t.get('presence'):
            for k in t.get('spellings', ()):
                by_key.setdefault(k, t)
    attached, left = [], []
    for e in civil_events:
        t = by_key.get(e['civil']['family_key'])
        if t is None:
            left.append((e['id'], 'no family of that surname in this townland story, so not told'))
            continue
        t.setdefault('civil', []).append(e)
        attached.append(e)
    return attached, left


def summary_event(name, events, display):
    """The civil records of a townland as one milestone beside the register and the census: how many births,
    marriages and deaths have been gathered for it, over what years, and how many of them are only possibly there.
    Counts each record once (a marriage that names two residents is one marriage). None when there are none."""
    if not events:
        return None
    rows = {}
    for e in events:
        rows.setdefault(e['civil']['row_id'], []).append(e)
    counts, doubtful, years = {'births': 0, 'marriages': 0, 'deaths': 0}, 0, []
    for evs in rows.values():
        c = evs[0]['civil']
        counts[c['kind'] + 's'] += 1
        doubtful += 1 if all(e['civil']['doubt'] for e in evs) else 0
        years.append(c['year'])
    a, z = min(years), max(years)
    label = str(a) if a == z else f'{a} to {z}'
    parts = [f'{counts[k]} {k if counts[k] != 1 else k[:-1]}' for k in ('births', 'marriages', 'deaths') if counts[k]]
    listed = parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]
    text = f'{listed} naming {display}, {label}.' + (f' {doubtful} of them are possibly there.' if doubtful else '')
    return {
        'id': f'{name.lower()}:civil:summary', 'type': 'civilsummary', 'milestone': False,
        'date': {'kind': 'range' if a != z else 'year', 'label': label, 'iso': str(a)}, 'sort': f'{a}-01-01', 'approximate_sort': True,
        'title': 'Civil records', 'text': text, 'people': [], 'media': [],
        'counts': counts, 'doubtful': doubtful,
        'association': {'basis': 'civil_place', 'label': 'The place is given in the record.'},
        'source': {'label': 'Civil registers of births, marriages and deaths', 'url': SOURCE_URL, 'reference': 'civil records'},
    }
