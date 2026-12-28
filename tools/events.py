"""The event feed behind the townland story (tools/build_story.py, tools/story_families.py).
Not run on its own. It collects the source events that genuinely name or belong to a townland, one event
per source record, and nothing is attributed to the townland unless the source says so.

Events collected:
  valuation   Griffith's Valuation, from the Libraries Ireland index (an approximate date, the 1850s)
  estate      the 1825 and 1831 estate records, counts only
  census      the 1901, 1911 and 1926 returns for the townland, from records/census.json
  baptism     a register baptism whose own place field reads exactly the townland name and whose
              reading is agreed or resolved. A disputed row is left out and reported. A row whose
              place is noted as blotted or doubtful is kept and marked, not hidden.
  marriage    a register marriage whose couple's or parents' residence reads exactly the townland, for a register
              that records residences (Drumhome). The Tawnawilly marriages record none, so none are collected.
  media       a photograph is attached to an event by the optional `event` column in media.csv.

Privacy (100/75/50, docs/ASSISTANT_GUIDE.md): a baptism is published only when it is 100 or more years old and a
marriage when it is 75 or more.
Census returns are published as the custodian released them.

The feed is internal data: the story places its beats in time order from these events. It is not a page of its
own, and this module reads files and writes nothing."""
import csv, datetime, json, pathlib, re
try:
    from tools import build, media, griffiths as gv
except ImportError:                  # run from the tools folder
    import build, media, griffiths as gv

ROOT = build.ROOT
REGISTER = ROOT / 'data' / 'source' / 'nli_parish' / 'tawnawilly' / 'raw' / 'tawnawilly_baptisms_raw.csv'
NORMALISED = ROOT / 'data' / 'source' / 'nli_parish' / 'tawnawilly' / 'normalised' / 'tawnawilly_baptisms_normalised.csv'
PLACE_STATED = ('verified', 'dictionary')
PLACE_DOUBTFUL = ('probable', 'possible')
REGISTER_LABEL = 'Tawnawilly parish register (Raphoe), NLI microfilm 04599/04'
# A single reader is the accepted reading for clear rows (docs/methods/image-only-source-method.md, section 3B), so it
# is published for every register, and what a reader marked doubtful is named in the story (the user, 2026-12-12).
PUBLISHED_READINGS = ('agreed', 'resolved', 'disputed', 'single_reader')
_NLI = ROOT / 'data' / 'source' / 'nli_parish'
# One entry for each parish register the stories read. `stated` and `doubtful` are the place statuses of its
# normalised file that attach a baptism to a townland firmly or with a 'possibly'.
REGISTERS = {
    'tawnawilly': {
        'parish': 'Tawnawilly', 'label': REGISTER_LABEL, 'url': 'https://registers.nli.ie/registers/vtls000631954',
        'raw': REGISTER, 'normalised': NORMALISED,
        'marriages': _NLI / 'tawnawilly' / 'normalised' / 'tawnawilly_marriages_normalised.csv',
        'readings': PUBLISHED_READINGS, 'stated': PLACE_STATED, 'doubtful': PLACE_DOUBTFUL, 'cover': True,
        'marriages_raw': _NLI / 'tawnawilly' / 'raw' / 'tawnawilly_marriages_raw.csv',
        # the register's marriages give no townland: it is taken from the records linked to each marriage
        'links': _NLI / 'tawnawilly' / 'normalised' / 'links.csv'},
    'drumhome': {
        'parish': 'Drumhome', 'label': 'Drumholm parish register (Raphoe), NLI microfilm 04599/06',
        'url': 'https://registers.nli.ie/parishes/1005',
        'raw': _NLI / 'drumhome' / 'raw' / 'drumhome_baptisms_raw.csv',
        'normalised': _NLI / 'drumhome' / 'normalised' / 'drumhome_baptisms_normalised.csv',
        'marriages': _NLI / 'drumhome' / 'normalised' / 'drumhome_marriages_normalised.csv',
        'marriage_label': 'Drumholm parish register (Raphoe), NLI microfilm 04599/07',
        'marriages_raw': _NLI / 'drumhome' / 'raw' / 'drumhome_marriages_raw.csv',
        'readings': PUBLISHED_READINGS, 'stated': ('exact', 'alias'), 'doubtful': (),
        'cover': False},
}
# What a reader marked doubtful that a baptism caption states, and how the caption names it.
DOUBT_WORDS = {'date': 'date', 'child': "child's name", 'father': "father's name", 'mother': "mother's name",
               'groom': "groom's name", 'bride': "bride's name"}
# The residences of a marriage entry that can attach it to a townland, in the order they are tried: the couple's own,
# then their parents'. A witness's residence never does (the user, 2026-12-12).
MARRIAGE_RESIDENCES = (('groom', 'groom_residence'), ('bride', 'bride_residence'),
                       ('groom_parents', 'groom_parents_residence'), ('bride_parents', 'bride_parents_residence'))
CENSUS_SOURCE = 'National Archives of Ireland, census of Ireland'
MONTHS = {m: i for i, m in enumerate(
    ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], start=1)}
MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
               'September', 'October', 'November', 'December']
BAPTISM_MIN_AGE = 100
MARRIAGE_MIN_AGE = 75
ASSOC_DIR = ROOT / 'data' / 'research' / 'associations'
TYPE_ORDER = {'family': 0, 'estate': -1, 'valuation': 0, 'baptism': 1, 'marriage': 1, 'census': 2}
ESTATE_DIR = ROOT / 'data' / 'source' / 'estate_records' / 'arran_donegal' / 'normalised'


def parse_date(text):
    """'11 Jun 1875' -> datetime.date. Anything incomplete (a month and year only, a year only,
    a clerk's 'Decr. 18th') returns None: the event is then not placed on an exact day."""
    m = re.fullmatch(r'\s*(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?\s+(\d{4})\s*', text or '')
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
    except ValueError:
        return None


def long_date(d):
    return f'{d.day} {MONTH_NAMES[d.month - 1]} {d.year}'


def parse_baptism(reading):
    """Split one register string ('date | child | F: x | M: y | place | S: a; b | priest') into
    the recorded parts, exactly as written. Returns None if it is not that shape."""
    parts = [p.strip() for p in (reading or '').split(' | ')]
    if len(parts) < 6:
        return None
    date, child, father, mother, place, sponsors = parts[:6]
    strip = lambda s, tag: s[len(tag):].strip() if s.startswith(tag) else s
    return {'date': date, 'child': child, 'father': strip(father, 'F:'), 'mother': strip(mother, 'M:'),
            'place': place, 'sponsors': [s.strip() for s in strip(sponsors, 'S:').split(';') if s.strip()]}


def baptism_title(parsed):
    """The card title. The register writes only the child's first name, so the surname shown is the
    father's recorded surname (his last word as written). With no father recorded the title names
    the mother in full instead, and never invents a surname for the child."""
    child = parsed['child']
    words = parsed['father'].split()
    if words:
        return f"Baptism of {child} {words[-1].rstrip('.,;')}"
    if parsed['mother'].strip():
        return f"Baptism of {child}, child of {parsed['mother'].strip()}"
    return f'Baptism of {child}'


def place_doubtful(row, parsed):
    note = row.get('comment', '')
    if row.get('status') == 'resolved' and (row.get('resolution_by') or '').strip() and \
            re.search(r'place', row.get('resolution_note', ''), re.I):
        return False          # a person has adjudicated the place against the page image
    return bool(re.search(r'place\s+(blotted|illegible|unclear|doubtful)', note, re.I) or '[?]' in parsed['place'])




def open_points(n):
    """The details a disputed entry leaves open, from the normalised row's `open_points` column, as
    [{'what', 'a', 'b'}]: a is the reading the row uses, b the other. Empty for a settled entry."""
    try:
        return json.loads(n.get('open_points') or '[]')
    except ValueError:
        return []


def read_rows(path):
    with pathlib.Path(path).open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def at_townland(row, name, logainm_id=''):
    """True when a normalised register row belongs to this townland: by Logainm ID, so two townlands of one
    name are never both given it. A row or a case without IDs falls back to the name."""
    if logainm_id and 'logainm_id' in row:
        return row['logainm_id'] == str(logainm_id)
    return (row.get('townland') or '').strip().casefold() == name.casefold()


def case_logainm_id(base):
    path = base / 'place.json'
    return str(json.loads(path.read_text(encoding='utf-8')).get('logainm_id', '')) if path.is_file() else ''


def join_name(first, last):
    return ' '.join(x for x in ((first or '').strip(), (last or '').strip()) if x)


def baptism_events(name, today, register=None, normalised=None, logainm_id=''):
    """Return (events, skipped), the baptisms of every register the stories read (REGISTERS) that belong to this
    townland. A `register` or `normalised` path reads that one file as the Tawnawilly register, which is how the
    tests give it a file of their own."""
    if register or normalised:
        cfg = dict(REGISTERS['tawnawilly'])
        cfg['raw'] = pathlib.Path(register) if register else cfg['raw']
        cfg['normalised'] = pathlib.Path(normalised) if normalised else cfg['normalised']
        return register_baptisms('tawnawilly', cfg, name, today, logainm_id)
    events, skipped = [], []
    for key, cfg in REGISTERS.items():
        e, s = register_baptisms(key, cfg, name, today, logainm_id)
        events += e
        skipped += s
    return events, skipped


def doubtful_fields(n):
    """The fields a reader marked doubtful in a normalised row, as a set of names."""
    return {x.strip() for x in (n.get('doubtful_fields') or '').split(';') if x.strip()}


def register_baptisms(key, cfg, name, today, logainm_id=''):
    """The baptisms of one register for one townland. Baptisms are read from the normalised register
    (DECISIONS.md, 2026-11-21): the place, date, names and sponsors are the normalised spellings, and a baptism is
    attached to a townland only when its normalised place is that townland. The raw file is joined by
    row_id for the page image, the reading status and the clerk's place notes, and its string stays
    on the event as `recorded`. A place that is verified or from the dictionary is stated; a probable
    place is kept and marked doubtful, so it is told with 'possibly'. A disputed entry is published with what its
    readings leave open named on the event (`uncertain`) and both readings kept (`readings`); one whose place is
    open is told with 'possibly'. A row a single reader marked doubtful (`doubtful_fields`) names the date or a
    name it states as unclear on the event (`unclear`), and a doubtful place is told with 'possibly'. A baptism with
    only a month is told by the month. Ambiguous, unresolved and unmapped places are never attributed. skipped
    lists rows that name the townland but are not published, with the reason, so nothing disappears silently."""
    raw_path, nor_path = cfg['raw'], cfg['normalised']
    events, skipped = [], []
    if not nor_path.is_file():
        return events, skipped
    raw = {r['row_id']: r for r in read_rows(raw_path)} if raw_path.is_file() else {}
    for n in read_rows(nor_path):
        if not at_townland(n, name, logainm_id):
            continue
        status = (n.get('townland_status') or '').strip()
        if status not in cfg['stated'] + cfg['doubtful']:
            continue
        row = raw.get(n['row_id'], {})
        reading = n.get('raw_status') or row.get('status')
        if reading not in cfg['readings']:
            skipped.append((n['row_id'], 'reading ' + (reading or 'unset') + ', not published'))
            continue
        iso = (n.get('date_iso') or '').strip()
        try:
            day = datetime.date.fromisoformat(iso)
            date = {'kind': 'exact', 'label': long_date(day), 'iso': day.isoformat()}
        except ValueError:
            # a register that gives only the month is told by the month (DECISIONS.md, 2026-12-12)
            if not re.fullmatch(r'\d{4}-\d{2}', iso):
                skipped.append((n['row_id'], 'no date, not placed'))
                continue
            day = datetime.date(int(iso[:4]), int(iso[5:7]), 1)
            date = {'kind': 'month', 'label': f'{MONTH_NAMES[day.month - 1]} {day.year}', 'iso': iso}
        if today.year - day.year < BAPTISM_MIN_AGE:
            skipped.append((n['row_id'], 'under 100 years old, not published'))
            continue
        raw_parsed = parse_baptism(row.get('resolved_reading') or '') or {'place': ''}
        if n.get('residence_as_written'):
            raw_parsed = {'place': n['residence_as_written']}
        marked = doubtful_fields(n)
        points = open_points(n)
        doubt = (status in cfg['doubtful'] or place_doubtful(row, raw_parsed) or 'residence' in marked
                 or any(p['what'] == 'place' for p in points))
        parsed = {'child': (n.get('child_forename') or '').strip(),
                  'father': join_name(n.get('father_forename'), n.get('father_surname')),
                  'mother': join_name(n.get('mother_forename'), n.get('mother_surname')),
                  'sponsors': [n[k].strip() for k in ('sponsor1', 'sponsor2', 'sponsor3', 'sponsor4') if (n.get(k) or '').strip()]}
        people = [{'name': parsed['child'], 'role': 'child baptised'}]
        if parsed['father']:
            people.append({'name': parsed['father'], 'role': 'father'})
        if parsed['mother']:
            people.append({'name': parsed['mother'], 'role': 'mother'})
        people += [{'name': s, 'role': 'sponsor'} for s in parsed['sponsors']]
        bits = []
        if parsed['father']:
            bits.append('Father: ' + parsed['father'] + '.')
        if parsed['mother']:
            bits.append('Mother: ' + parsed['mother'] + '.')
        if parsed['sponsors']:
            bits.append('Sponsors: ' + ' and '.join(parsed['sponsors']) + '.')
        written = raw_parsed['place'].rstrip('?[] ').strip()
        if written and written.casefold() != name.casefold():
            label = f'The page writes the place as {written}, read as {name}.'
        elif doubt:
            label = ('The place is unclear on the page and reads as ' if marked else
                     'The place is blotted on the page and reads as ') + name + '.'
        else:
            label = 'The page gives the place as ' + name + '.'
        events.append({
            'id': f'{name.lower()}:baptism:{n["row_id"]}',
            'type': 'baptism',
            'register': key,
            'date': date,
            'sort': day.isoformat(),
            'title': baptism_title(parsed),
            'text': ' '.join(bits),
            'people': people,
            'media': [],
            'association': {'basis': 'page_place_doubtful' if doubt else 'page_place', 'label': label},
            'source': {'label': cfg['label'] + ', page ' + str(n['page']),
                       'url': row.get('image_url', ''), 'reference': n['row_id']},
            'recorded': row.get('resolved_reading') or row.get('reading_1', ''),
        })
        unclear = [DOUBT_WORDS[f] for f in ('date', 'child', 'father', 'mother') if f in marked]
        if unclear:
            events[-1]['unclear'] = unclear
        if reading == 'disputed':
            events[-1]['uncertain'] = points
            events[-1]['readings'] = [row.get('reading_1', ''), row.get('reading_2', '')]
    return events, skipped


def linked_places(cfg):
    """Where the records linked to each marriage (cfg['links']) place the couple: {marriage row_id: [place]}. The
    anchor of a link is the parish marriage. A civil marriage linked as the same event gives each party's residence;
    a child's baptism or birth gives where the couple were living on that date. Nothing is followed from one anchor to
    another, and a townland is never stored: it is read from the linked record each time."""
    path = cfg.get('links')
    if not path or not path.is_file():
        return {}
    try:
        from tools import civil_story as cs
    except ImportError:
        import civil_story as cs
    civil = {}
    for o in cs._observations():      # read once and held; reading them for every marriage is slow
        civil[(o['row_id'], o['role'])] = o
    baptisms = {r['row_id']: r for r in read_rows(cfg['normalised'])}
    out = {}
    for link in read_rows(path):
        ref, found = link['linked_row_id'], []
        if link['relationship'] == 'same_event':
            for party in ('groom', 'bride'):
                if o := civil.get((ref, party)):
                    found.append((party, 'civil_marriage', o['logainm_id'], o['event_date_iso'], False))
        elif link['relationship'] == 'child_of_couple':
            if o := civil.get((ref, 'child')):
                found.append(('couple', 'child_birth', o['logainm_id'], o['event_date_iso'], False))
            elif (b := baptisms.get(ref)) and b['raw_status'] in cfg['readings']:
                status = b['townland_status']
                if status in cfg['stated'] + cfg['doubtful']:
                    found.append(('couple', 'child_baptism', b['logainm_id'], b['date_iso'], status in cfg['doubtful']))
        for party, source, lid, iso, doubtful in found:
            if lid and iso:
                out.setdefault(link['anchor_row_id'], []).append(
                    {'party': party, 'source': source, 'logainm_id': str(lid), 'iso': iso, 'evidence_row_id': ref,
                     'doubtful': doubtful or link['confidence'] != 'certain'})
    return out


def places_here(places, logainm_id):
    """The places of one marriage that are this townland: its own civil entry where that names it, otherwise the
    earliest child's record that does."""
    here = [p for p in places if p['logainm_id'] == str(logainm_id)]
    return ([p for p in here if p['source'] == 'civil_marriage']
            or sorted(here, key=lambda p: (p['iso'], p['evidence_row_id']))[:1])


def marriage_events(name, today, logainm_id=''):
    """Return (events, skipped), the marriages of every register that records residences (REGISTERS) and that
    belong to this townland. A marriage belongs to a townland where the couple's own residence, or their parents',
    reads exactly that townland or a spelling the user verified (a witness's residence does not). It is told with
    'possibly' only when every residence that places it was marked doubtful by the reader. A marriage must be 75
    or more years old. skipped lists marriages that name the townland but are not published, with the reason."""
    events, skipped = [], []
    for key, cfg in REGISTERS.items():
        path = cfg['marriages']
        if not path.is_file():
            continue
        rows, links = read_rows(path), linked_places(cfg)
        if not rows or not (cfg.get('links') or 'groom_logainm_id' in rows[0]):
            continue                     # this register's marriage file carries no residences
        raw = {r['row_id']: r for r in read_rows(cfg['marriages_raw'])} if cfg.get('marriages_raw') and cfg['marriages_raw'].is_file() else {}
        for n in rows:
            linked = places_here(links.get(n['row_id'], []), logainm_id) if cfg.get('links') else []
            if cfg.get('links'):
                parties = {p['party'] for p in linked}
                via = [who for who in ('groom', 'bride') if who in parties or 'couple' in parties]
            else:
                via = [who for who, _ in MARRIAGE_RESIDENCES
                       if (n.get(who + '_townland') or n.get(who + '_residence_as_written')) and
                       at_townland({'logainm_id': n.get(who + '_logainm_id', ''), 'townland': n.get(who + '_townland', '')},
                                   name, logainm_id)]
            if not via:
                continue
            reading = n.get('raw_status')
            if reading not in cfg['readings']:
                skipped.append((n['row_id'], 'reading ' + (reading or 'unset') + ', not published'))
                continue
            iso = (n.get('date_iso') or '').strip()
            try:
                day = datetime.date.fromisoformat(iso)
                date = {'kind': 'exact', 'label': long_date(day), 'iso': day.isoformat()}
            except ValueError:
                if not re.fullmatch(r'\d{4}-\d{2}', iso):
                    skipped.append((n['row_id'], 'no date, not placed'))
                    continue
                day = datetime.date(int(iso[:4]), int(iso[5:7]), 1)
                date = {'kind': 'month', 'label': f'{MONTH_NAMES[day.month - 1]} {day.year}', 'iso': iso}
            if today.year - day.year < MARRIAGE_MIN_AGE:
                skipped.append((n['row_id'], 'under 75 years old, not published'))
                continue
            marked = doubtful_fields(n)
            doubt = all((who + '_residence') in marked for who in via)
            groom = join_name(n.get('groom_forename'), n.get('groom_surname'))
            bride = join_name(n.get('bride_forename'), n.get('bride_surname'))
            witnesses = [n[k].strip() for k in ('witness1', 'witness2', 'witness3') if (n.get(k) or '').strip()]
            people = [{'name': groom, 'role': 'groom'}, {'name': bride, 'role': 'bride'}]
            people += [{'name': w, 'role': 'witness'} for w in witnesses]
            bits = ['Groom: ' + groom + '.', 'Bride: ' + bride + '.']
            if witnesses:
                bits.append('Witnesses: ' + ' and '.join(witnesses) + '.')
            # the family a marriage is told in is the surname of the party who lived at the townland
            whose = 'groom' if via[0] in ('groom', 'groom_parents') else 'bride'
            events.append({
                'id': f'{name.lower()}:marriage:{n["row_id"]}',
                'type': 'marriage',
                'register': key,
                'date': date,
                'sort': day.isoformat(),
                'title': f'Marriage of {groom} and {bride}',
                'text': ' '.join(bits),
                'people': people,
                'media': [],
                'via': via,
                'whose': whose,
                'association': {'basis': 'page_place_doubtful' if doubt else 'page_place',
                                'label': 'The page gives ' + ('a residence' if doubt else 'the residence') +
                                         ' at ' + name + '.'},
                'source': {'label': cfg.get('marriage_label', cfg['label']) + ', page ' + str(n['page']),
                           'url': raw.get(n['row_id'], {}).get('image_url', ''), 'reference': n['row_id']},
                'recorded': (raw.get(n['row_id'], {}).get('resolved_reading') or raw.get(n['row_id'], {}).get('reading_1', '')),
            })
            if linked:
                events[-1]['linked'] = linked
                events[-1]['association'] = {
                    'basis': 'linked_record_doubtful' if all(p['doubtful'] for p in linked) else 'linked_record',
                    'label': 'The residence is taken from a linked record.'}
            unclear = [DOUBT_WORDS[f] for f in ('date', 'groom', 'bride') if f in marked]
            if unclear:
                events[-1]['unclear'] = unclear
    return events, skipped


def printed_plots(rows):
    """The plot numbers a printed Griffith's page carries: '4 to 6', '8, 9', '41 a' and the like, as a set."""
    out = set()
    for r in rows:
        t = str(r.get('lot', '')).strip()
        for a, b in re.findall(r'(\d+)\s*to\s*(\d+)', t):
            out |= set(range(int(a), int(b) + 1))
        out |= {int(x) for x in re.findall(r'\d+', re.sub(r'\d+\s*to\s*\d+', '', t))}
    return out


def valuation_event(base, name):
    """Griffith's as one milestone. Taken from the Libraries Ireland index when the case has one,
    otherwise from the authored transcription in content.json."""
    label, url, ref, count, noun = "Griffith's Valuation", '', '', 0, 'occupiers are named for the townland'
    idx = base / 'records' / 'griffiths_index.json'
    irows = []
    if idx.is_file():
        data = json.loads(idx.read_text(encoding='utf-8'))
        irows = [r for r in data.get('rows', []) if r.get('role') == 'occupier']
    printed = gv.load(base.name, base.parent.parent)
    if printed:
        # the printed page, as transcribed, is the count: its numbered plots, not index entries
        label = f"Griffith's Valuation, Parish of {printed['parish']}, our transcription"
        ref = 'data/source/griffiths/printed'
        plots = printed_plots(printed['rows'])
        if plots and plots == set(range(1, max(plots) + 1)):
            count, noun = len(plots), 'plots are numbered for the townland'
        else:
            count = sum(not r['nofamily'] for r in printed['rows'])
            noun = 'entries name an occupier (a person may appear in more than one)'
        if irows:
            label, url = label + ', and the Libraries Ireland index', irows[0].get('listing_url', '')
    elif irows:
        count = len(irows)
        label, url = "Griffith's Valuation, Libraries Ireland index", irows[0].get('listing_url', '')
        ref = f"index place {data.get('griffiths_place_id', '')}"
    if not count:
        return None
    ev = {
        'id': f'{name.lower()}:valuation:griffiths',
        'type': 'valuation',
        'milestone': True,
        'date': {'kind': 'range', 'label': 'The 1850s', 'iso': '1850/1859'},
        'sort': '1855-07-01',
        'approximate_sort': True,
        'title': "Griffith's Valuation",
        'text': f'The land and its occupiers were valued and listed. {count} {noun}.',
        'people': [],
        'media': [],
        'association': {'basis': 'townland_entry', 'label': 'A valuation entry for the townland.'},
        'source': {'label': label, 'url': url, 'reference': ref},
    }
    if gr := griffiths_names(base):
        ev['griffiths_rows'] = gr
    return ev


def _title_name(s):
    return re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m.group(1).upper(), ' '.join(s.split()).title())


def griffiths_names(base):
    """The occupiers for the story's names panel: our transcription of the printed page (plot, occupier and
    total valuation) where the townland is complete, otherwise the Libraries Ireland index (position and
    name). Names as written; none are joined."""
    idx = base / 'records' / 'griffiths_index.json'
    rows = gv.occupiers(base.name, base.parent.parent)
    if rows:
        out = [{'ref': r['lot'], 'name': r['occ'], 'value': r['total']} for r in rows]
        return {'refhead': 'Lot', 'rows': out, 'credit': "Transcribed from the printed page of Griffith's Valuation."}
    if idx.is_file():
        rows = [r for r in json.loads(idx.read_text(encoding='utf-8')).get('rows', []) if r.get('role') == 'occupier']
        out = [{'ref': str(r.get('position', '')), 'name': _title_name(f"{r.get('forename', '')} {r.get('surname', '')}")} for r in rows]
        return {'refhead': 'Index', 'rows': out, 'credit': "From the Libraries Ireland Griffith's Valuation index."} if out else None
    return None


def estate_events(base, name):
    """Estate records before Griffith's (the Lough 1825 map, the 1831 Arran rental), one event per dated
    source. Read from data/source/estate_records/arran_donegal/normalised/<slug>_holdings_observations.csv
    when the case has one. Rows dated to a decade (Griffith's) are left to the valuation event."""
    path = ESTATE_DIR / (base.name + '_holdings_observations.csv')
    if not path.is_file():
        return []
    groups = {}
    for row in read_rows(path):
        year = (row.get('source_date') or '').strip()
        if year.isdigit():
            groups.setdefault((year, row['source']), []).append(row)
    out = []
    for (year, source), rows in sorted(groups.items()):
        holdings = len({r['holding_id'] for r in rows})
        tenants = len(rows)
        text = f'{tenants} tenants are named in {holdings} holdings.' if holdings != tenants else f'{tenants} tenants are named.'
        sheet = []
        for r in rows:
            who = ' '.join(x for x in (r.get('forename_as_written', '').strip(), r.get('surname_as_written', '').strip()) if x)
            sheet.append({'ref': r['holding_id'], 'name': who, 'rent': (r.get('yearly_rent') or '').strip(),
                          'note': (r.get('notes') or '').strip()})
        out.append({
            'id': f'{name.lower()}:estate:{year}',
            'type': 'estate',
            'milestone': True,
            'date': {'kind': 'year', 'label': year, 'iso': year},
            'sort': f'{year}-01-01',
            'approximate_sort': True,
            'title': f'The estate record of {year}',
            'text': text,
            'estate': {'holdings': holdings, 'tenants': tenants, 'source': source, 'id_type': rows[0].get('id_type', ''), 'rows': sheet},
            'people': [],
            'media': [],
            'association': {'basis': 'townland_entry', 'label': 'An estate record for the townland.'},
            'source': {'label': source, 'url': '', 'reference': path.name},
        })
    return out


def family_events(base, name):
    """Family beats for the story, from `<slug>_family_beats.csv` in data/research/associations. Each row
    names the families it tells (surnames, separated by semicolons) and carries a caption authored in plain
    voice. Every row is published; there is no approval step (DECISIONS.md, 2026-12-19)."""
    beats = ASSOC_DIR / (base.name + '_family_beats.csv')
    if not beats.is_file():
        return []
    out = []
    for i, row in enumerate(read_rows(beats), start=1):
        fams = [f.strip() for f in row['families'].split(';')]
        out.append({
            'id': f'{name.lower()}:family:{i:02d}',
            'type': 'family',
            'milestone': True,
            'date': {'kind': 'range', 'label': 'From 1825', 'iso': ''},
            'sort': row['sort'],
            'approximate_sort': True,
            'title': 'The ' + ' and '.join(fams) + (' family' if len(fams) == 1 else ' families'),
            'text': row['caption'],
            'people': [],
            'media': [],
            'association': {'basis': 'authored_family_beat', 'label': 'A family told from the estate records and Griffith\'s Valuation.'},
            'source': {'label': 'Estate records and Griffith\'s Valuation, family holdings',
                       'url': '', 'reference': beats.name},
        })
    return out


def read_census(base):
    """records/census.json of a case, by year. A town's returns number households within each street (the written
    label in `st`), so the same number recurs; the numbers are made unique within the year here, in order of first
    appearance, so that a household is one thing wherever the pipeline groups by it. The file itself is untouched."""
    path = base / 'records' / 'census.json'
    census = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    for rows in census.values():
        if not any('st' in p for p in rows):
            continue
        seen = {}
        for p in rows:
            p['h'] = seen.setdefault((p.get('st', ''), p.get('h')), len(seen) + 1)
    return census


def census_events(base, name, spellings):
    path = base / 'records' / 'census.json'
    if not path.is_file():
        return []
    census = read_census(base)
    out = []
    for year in sorted(census):
        people = census[year]
        if not people:
            continue
        houses = len({p.get('h') for p in people})
        # the people in each household, in the order the return lists the households, for the dots
        sizes = {}
        for p in people:
            sizes[p.get('h')] = sizes.get(p.get('h'), 0) + 1
        # the head of each household, in the same order, for the heads list that follows the dots
        heads = []
        for hid in sizes:
            members = [p for p in people if p.get('h') == hid]
            head = next((p for p in members if str(p.get('r', '')).lower().startswith('head')), members[0])
            heads.append({'h': hid, 'f': str(head.get('f', '')).strip(), 's': str(head.get('s', '')).strip(), 'a': head.get('a', ''),
                          'members': [{'r': str(p.get('r', '')).strip(), 'f': str(p.get('f', '')).strip(),
                                       's': str(p.get('s', '')).strip(), 'a': p.get('a', '')} for p in members]})
        spelled = spellings.get(year, name)
        out.append({
            'id': f'{name.lower()}:census:{year}',
            'type': 'census',
            'milestone': True,
            'date': {'kind': 'year', 'label': year, 'iso': year},
            'sort': f'{year}-01-01',
            'approximate_sort': True,
            'title': f'The {year} census',
            'text': f'{len(people)} people in {houses} households were recorded in the townland.',
            'household_sizes': list(sizes.values()),
            'heads': heads,
            'people': [],
            'media': [],
            'association': {'basis': 'return_for_townland',
                            'label': ('The return names the townland as ' + spelled + '.'
                                      if spelled != name else 'A return for the townland.')},
            'source': {'label': CENSUS_SOURCE + ', ' + year, 'url': build.NAT_ARCHIVES, 'reference': year},
        })
    return out


def media_items(name):
    """Return (found, background, rows_by_event, unplaced). The first header image is the page
    background. Any other photograph appears only on an event: media.csv has an optional `event`
    column holding an event id. A photograph with no event is not attached to any event in the feed (an
    undated photograph is never placed), and is listed in `unplaced` so it is not lost silently."""
    found = build.media_for(name)
    sheet = build.case_dir(name, ROOT) / 'media' / 'media.csv'
    event_of = {}
    if sheet.is_file():
        with sheet.open(encoding='utf-8-sig', newline='') as h:
            for r in csv.DictReader(h):
                row = {(k or '').strip().lower(): (v or '').strip() for k, v in r.items() if k is not None}
                if row.get('event'):
                    event_of[row.get('file', '')] = row['event']
    background, by_event, unplaced = None, {}, []
    for r in found['rows']:
        if r.get('scope') == 'townland' and background is None:
            background = r
        elif r['file'] in event_of:
            by_event.setdefault(event_of[r['file']], []).append(r)
        else:
            unplaced.append(r['file'])
    return found, background, by_event, unplaced


def case_identity(base):
    """The case's name and census spellings. An authored townland.json wins. A case that is only a
    Logainm place record (no authored files) takes its name from place.json, so every case can have
    an event feed from the records it holds."""
    authored = base / 'townland.json'
    if authored.is_file():
        return json.loads(authored.read_text(encoding='utf-8'))
    place = json.loads((base / 'place.json').read_text(encoding='utf-8'))
    name = place['name_en'] + ' Town' if place.get('place_type') == 'town' else place['name_en']   # a town is not the townland of the same name
    return {'name': name, 'census_spelling': {}}


def events_for(name, today=None):
    """The event feed for one case: {'events': [...], 'skipped': [...], 'town': {...}}"""
    today = today or datetime.date.today()
    base = build.case_dir(name, ROOT)
    town = case_identity(base)
    spell = town.get('census_spelling', {})
    display = town.get('name', name.title())
    events = []
    val = valuation_event(base, display)
    if val:
        events.append(val)
    events += estate_events(base, display)
    events += family_events(base, display)
    events += census_events(base, display, spell)
    bap, skipped = baptism_events(display, today, logainm_id=case_logainm_id(base))
    events += bap
    mar, mskipped = marriage_events(display, today, logainm_id=case_logainm_id(base))
    events += mar
    skipped += mskipped
    events.sort(key=lambda e: (e['sort'], TYPE_ORDER.get(e['type'], 9), e['id']))
    return {'events': events, 'skipped': skipped, 'town': town}
