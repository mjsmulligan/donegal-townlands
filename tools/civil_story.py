"""Civil events for the townland story (WP24, docs/TOWNLAND_STORY_SPEC.md).

Reads the derived observations (tools/civil_observations.py) and gives the story one event for each birth, marriage
or death that places a named person at a townland. Not run on its own; it reads files and writes nothing.

Who the event is about:
  birth      the child, in the family of the child's surname
  death      the person who died
  marriage   each party whose residence is this townland, in that party's family

How sure the place is. Provenance (study note, site, image) plays no part:
  stated     the place is a townland's own name or an agreed alias, and no research question is open on it. The
             beat is told plainly. A marriage's place is held as the residence of the party it is recorded for.
  possible   an open row of data/reference/civil_research_questions.csv names the record. The beat says
             "possibly", once. A source comment that explains an interpretation does not by itself cause this.

Nothing here is linked across records: each event stands on its own, as a stage 1 source does. A family is a surname
as recorded, grouped only through rows of the dictionary. The event's
`family_key` is the surname as recorded, in the dictionary's key form, and the story matches it to a thread.

No age limit is applied: civil records come from public sources that have already applied their own privacy checks.
"""
import datetime
import functools
import json
import pathlib

try:
    from tools import civil_observations as co, civil_records as cr, events as bt, variants_reference as vr
except ImportError:                  # run from the tools folder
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
PLACE_STATUS_STATED = ('exact', 'alias')
NONE_WORDS = ('', 'n/a', 'na', 'none')


@functools.lru_cache(maxsize=1)
def _observations():
    return co.observations()


@functools.lru_cache(maxsize=1)
def _source_rows():
    return {r['row_id']: r for kind in cr.COLUMNS for r in cr.read(cr.DIR / (kind + '.csv'))[1]}


def clear_cache():
    _observations.cache_clear()
    _source_rows.cache_clear()


def _cells(r, *cols):
    return ', '.join(v for v in (_real((r.get(c) or '').strip()) for c in cols) if v)


def _pairs(r):
    """(label, value) for what a source row holds, in the register's order. An empty cell gives an empty value."""
    kind = r['record_type']
    if kind == 'marriage':
        def party(side):
            age = r.get(f'{side}_age')
            bits = [_cells(r, f'{side}_name'), f'age {age}' if age else '',
                    _cells(r, f'{side}_condition', f'{side}_rank', f'{side}_residence')]
            return ', '.join(b for b in bits if b)

        return [('Married', _cells(r, 'date_married')), ('Chapel', _cells(r, 'church')), ('Groom', party('groom')),
                ("Groom's father", _cells(r, 'groom_father_name', 'groom_father_rank')), ('Bride', party('bride')),
                ("Bride's father", _cells(r, 'bride_father_name', 'bride_father_rank')),
                ('Married by', _cells(r, 'minister')),
                ('Witnesses', ' and '.join(w for w in (r.get('witness_1'), r.get('witness_2')) if w))]
    if kind == 'birth':
        return [('Born', _cells(r, 'date_born')), ('Place', _cells(r, 'place_born')), ('Child', _cells(r, 'child_name')),
                ('Sex', _cells(r, 'sex')), ('Father', _cells(r, 'father_name', 'father_rank', 'father_residence')),
                ('Mother', _cells(r, 'mother_name')),
                ('Informant', _cells(r, 'informant', 'informant_qualification', 'informant_residence')),
                ('Registered', _cells(r, 'date_registered'))]
    return [('Died', _cells(r, 'date_died')), ('Place', _cells(r, 'place_died')), ('Name', _cells(r, 'name')),
            ('Sex', _cells(r, 'sex')), ('Condition', _cells(r, 'condition')), ('Age', _cells(r, 'age')),
            ('Occupation', _cells(r, 'rank')), ('Cause', _cells(r, 'cause')),
            ('Informant', _cells(r, 'informant', 'informant_qualification', 'informant_residence')),
            ('Registered', _cells(r, 'date_registered'))]


CREDIT = {
    'study_note': 'From earlier research notes, not a transcription of the register entry. Only what the notes hold is shown.',
    'site_transcript': 'Copied from the record page. Civil Records, irishgenealogy.ie.',
    'image_read': "Transcribed as written from the register entry; spellings are the clerk's. Civil Records, irishgenealogy.ie.",
}
CREDIT['image_checked'] = CREDIT['image_read']


def register_images(rows):
    """The register images of these source rows that are held in the media library: the file (its path inside
    docs/media/) and the custodian's credit for the entry, in the wording the user gave (2026-12-21). The crop of the
    entry itself (civil-<kind>-<image_id>-<entry_no>.jpg) is used where held, otherwise the whole page. One file once."""
    pages = {}
    for r in rows:
        kind, image = r['record_type'], (r.get('image_id') or '').strip()
        entry_no = (r.get('entry_no') or '').strip()
        file = f'sources/civil-registers/civil-{kind}-{image}-{entry_no}.jpg'
        crop = bool(entry_no) and (ROOT / 'docs' / 'media' / file).is_file()
        if not crop:
            file = f'sources/civil-registers/civil-{kind}-{image}.jpg'
        if not image or not (ROOT / 'docs' / 'media' / file).is_file():
            continue
        names = ('groom_name', 'bride_name') if kind == 'marriage' else ('child_name',) if kind == 'birth' else ('name',)
        name = ' and '.join(v for v in (_real((r.get(c) or '').strip()) for c in names) if v)
        district = (r.get('registrar_district') or '').strip()
        entry = ', '.join(v for v in (name, _cells(r, cr.DATE_FIELD[kind + 's']), district and district + ' district',
                                      'Group Registration ID ' + image) if v)
        page = pages.setdefault(file, {'file': file, 'kind': kind, 'crop': crop, 'entries': [], 'numbers': []})
        page['entries'].append(f'Civil {kind.capitalize()} Register entry for {entry}.')
        if r.get('entry_no'):
            page['numbers'].append(r['entry_no'])
    out = []
    for p in pages.values():
        n = p['numbers']
        where = ('Entry ' if len(n) == 1 else 'Entries ') + ', '.join(n) + ' on this page. ' if n else ''
        alt, note = f"Page of the civil {p['kind']} register", where + 'Tap the image to enlarge it.'
        if p['crop']:
            alt = f"Entry {n[0]} in the civil {p['kind']} register"
            note = f'Entry {n[0]} of the register page. Tap the image to enlarge it.'
        out.append({'file': p['file'], 'alt': alt, 'note': note,
                    'credit': ' '.join(p['entries']) + ' Image courtesy of the General Register Office.'})
    return out


def civil_transcript(row_ids):
    """The panel of a civil beat: whatever each of its source rows holds, as written, with the register page where
    it is held. A study note is headed as a research note and never as a register
    entry; a name it gives by forename alone is shown that way. None when no row is held."""
    # a marriage whose groom and bride belong to one family thread is passed once for each party: it is one row
    held = [r for r in (_source_rows().get(i) for i in dict.fromkeys(row_ids)) if r]
    if not held:
        return None

    def title(r):
        kind = r['record_type'].capitalize()
        year = cr.year_in(r.get(cr.DATE_FIELD[r['record_type'] + 's']))
        if r.get('provenance') == 'study_note':
            return ', '.join(x for x in (f'{kind}: research note', year and str(year)) if x)
        where = (r.get('registrar_district') and f"{r['registrar_district']} district", year and str(year),
                 r.get('entry_no') and f"entry {r['entry_no']}")
        return ', '.join([f'{kind} register'] + [x for x in where if x])

    rows = []
    for r in held:
        if len(held) > 1:
            rows.append({'group': True, 'ref': '', 'name': title(r), 'rent': '', 'note': ''})
        rows += [{'ref': a, 'name': b, 'rent': '', 'note': ''} for a, b in _pairs(r) if b]
    heading = title(held[0])
    if len(held) > 1:
        heading = f"{held[0]['record_type'].capitalize()} records"
    credits = list(dict.fromkeys(CREDIT.get(r.get('provenance'), CREDIT['study_note']) for r in held))
    out = {'title': heading, 'refhead': 'Entry', 'renthead': '', 'rows': rows, 'credit': ' '.join(credits)}
    if images := register_images(held):
        out['images'] = images
    return out


def logainm_id(name):
    path = bt.build.case_dir(name, ROOT) / 'place.json'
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
    """The civil events of the townland `name` (its folder name), in time order. Each event has `civil`, the data its beat is told from."""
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
            if not o or o.get('logainm_id') != lid:
                continue
            when = _date(o)
            if not when:
                continue
            date, sort, precise = when
            surname = (o.get('surname_as_recorded') or '').strip()
            if not surname and kind == 'birth' and role == 'child':
                # A civil birth entry gives the child a forename only; the child is placed in the father's family.
                surname = ((roles.get('father') or {}).get('surname_as_recorded') or '').strip()
            if not surname:
                continue
            question = questions.get((row_id, role)) or questions.get((row_id, ''))
            stated = o['place_status'] in PLACE_STATUS_STATED and not question
            subject = _name(o)
            if not (o.get('surname_as_recorded') or '').strip() and surname:
                subject = ' '.join(x for x in ((o.get('forename') or o.get('name_as_written') or '').strip(), surname) if x)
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
                # told the same way in both families' stories: the groom first, then the bride
                first, second = (civil['spouse'], subject) if role == 'bride' and civil['spouse'] else (subject, civil['spouse'])
                who = first + (' married ' + second if second else ' married')
                title = 'Marriage of ' + first + (' and ' + second if second else '')
                parts = [f'{who} on {date["label"]}.' if precise else f'{subject} married in {date["label"]}.']
            if question:
                basis = 'civil_place_question'
            else:
                basis = 'civil_residence' if kind == 'marriage' else 'civil_place'
            label = {'civil_place': 'The place is given in the record.',
                     'civil_residence': "The place is held as this party's residence.",
                     'civil_place_question': 'Open research question: ' + (question or '')}[basis]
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
