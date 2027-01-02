"""Families for the townland story (docs/TOWNLAND_STORY_SPEC.md).

For the story a family is a surname (DECISIONS.md, 2026-11-25). Spellings group only through rows of
data/reference/surname_variants.csv, as everywhere else in the project. This module reads the records a case
holds and gives the story four things:

  names      the family names each source carries, for the milestone captions, and the number of families
  threads    one thread for each told family: its census households by year, as events the story can cite,
             and where the family appears, which is what the highlight rule ranks
  highlights the families the exploration hub lists first, chosen by rule or by the user's list
  the rule   longest presence first (first source to last), then the most sources, then the most census households

Nothing here changes a source or a variant row. A family with no census household in a year gets no beat for
that year: absence from a return is not told as a departure (TOWNLAND_STORY_SPEC)."""
import csv
import json
import re

try:
    from tools import build, events as bt, variants_reference as vr, griffiths as gv
except ImportError:                  # run as a script from tools/
    import build, events as bt, variants_reference as vr, griffiths as gv

HIGHLIGHTS = 2
CENSUS_YEARS = ('1901', '1911', '1926')
COVERS = 'covers_census_years'
CERTAINTY_NOTE = 'Households headed by the surname.'


def _read(path):
    with open(path, encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def _head(row):
    return str(row.get('r', '')).lower().startswith('head')


class Labels:
    """Spelling to family label. A dictionary row gives its label; otherwise the spelling as recorded, in the
    mixed case a source gave it (Griffith's index is in capitals, so the case comes from another source)."""

    def __init__(self, mixed_case_spellings):
        self.verified = {}
        for r in vr.load():
            for s in r['spellings']:
                self.verified[vr.key(s)] = r['label']
        self.shown = {}
        for s in mixed_case_spellings:
            if s and s != s.upper():
                self.shown.setdefault(vr.key(s), s)

    def __call__(self, spelling):
        k = vr.key(spelling)
        return self.verified.get(k) or self.shown.get(k) or re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m.group(1).upper(), str(spelling).strip().title())

    def spellings_of(self, label):
        """Every spelling a label stands for: the dictionary row's list, or the label itself. A label like
        'Gethins (McGettigan)' stands for each name in it."""
        out = set()
        for token in re.split(r'[()]', label):
            token = token.strip()
            if not token:
                continue
            k = vr.key(token)
            out.add(k)
            for r in vr.load():
                if k in {vr.key(s) for s in r['spellings']}:
                    out |= {vr.key(s) for s in r['spellings']}
        return out


def _estate_rows(base):
    path = bt.ESTATE_DIR / (base.name + '_holdings_observations.csv')
    return [r for r in _read(path) if (r.get('source_date') or '').strip().isdigit()] if path.is_file() else []


def _occupier(occ):
    """Split a transcribed occupier such as 'Edward McCool (Long)' into surname and forename. A bracketed byname
    ((Long), (Wee), (Lough Cull)) tells namesakes apart on the page; it is not part of the surname, so it is
    taken off before the last word is read and kept as 'byname'."""
    byname = ' '.join(b.strip() for b in re.findall(r'\(([^)]*)\)', occ))
    words = re.sub(r'\([^)]*\)', ' ', occ).split()
    return {'surname': words[-1], 'forename': ' '.join(words[:-1]), 'byname': byname, 'role': 'occupier'}


def _griffiths_rows(base):
    """The occupiers of Griffith's, as {'surname', 'forename'}. Our transcription of the printed page is the
    count the story uses (see events.valuation_event); the Libraries Ireland index is the fallback."""
    rows = gv.occupiers(base.name, base.parent.parent)
    if rows:
        return [_occupier(re.sub(r',? (sen|jun)\.$', '', r['occ'])) for r in rows]
    path = base / 'records' / 'griffiths_index.json'
    if not path.is_file():
        return []
    return [r for r in json.loads(path.read_text(encoding='utf-8')).get('rows', []) if r.get('role') == 'occupier']


def _census(base):
    return bt.read_census(base)


def valuation_event(name, i, fams, spellings):
    """The family's own lines of our Griffith's transcription (lot, name, valuation and printed page), or None when
    the townland has no complete transcription or none of its occupiers bears the name."""
    rows = [r for r in gv.occupiers(name, build.case_dir(name, build.ROOT).parent.parent)
            if vr.key(_occupier(re.sub(r',? (sen|jun)\.$', '', r['occ']))['surname']) in spellings]
    if not rows:
        return None
    return {'id': f'{name.lower()}:familyvaluation:{i:02d}', 'type': 'family_valuation', 'milestone': False,
            'date': {'kind': 'range', 'label': 'The 1850s', 'iso': '1850/1859'}, 'sort': '1855-07-01',
            'approximate_sort': True, 'title': f'The {" and ".join(fams)} family in Griffith\'s Valuation',
            'text': f'The {" and ".join(fams)} family are listed in Griffith\'s Valuation.', 'people': [], 'media': [],
            'family': f'{name.lower()}:family:{i:02d}', 'rows': rows,
            'association': {'basis': 'census_surname', 'label': CERTAINTY_NOTE},
            'source': {'label': "Griffith's Valuation, our transcription of the printed page", 'url': '',
                       'reference': 'data/source/griffiths/printed'}}


def written(base):
    """Every surname as the estate, Griffith's and census records of a case write it."""
    census = _census(base)
    return ([(r.get('surname_as_written') or '').strip() or r.get('interpreted_surname', '') for r in _estate_rows(base)]
            + [r.get('surname', '') for r in _griffiths_rows(base)]
            + [p.get('s', '') for y in census for p in census[y]])


def _top(counter, n=3):
    return [k for k, _ in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0].casefold()))[:n]]


def _named(label):
    """False for a blank surname (a religious Sister returned by her name in religion, say) and for the
    placeholder 'unresolved': neither is a family, so neither is counted or listed."""
    return bool(str(label).strip()) and str(label).strip().lower() != 'unresolved'


def names(base):
    """{'labels': Labels, 'estate': {year: [label]}, 'valuation': [label], 'census': {year: [label]},
    'families': int}. The lists are the most common family names in each source, for the milestone captions.
    `families` counts the distinct family names across every source the case holds."""
    estate, grif, census = _estate_rows(base), _griffiths_rows(base), _census(base)
    labels = Labels([r.get('interpreted_surname', '') for r in estate] + [p.get('s', '') for y in census for p in census[y]])
    every = set()
    out = {'labels': labels, 'estate': {}, 'valuation': [], 'census': {}}
    by_year = {}
    for r in estate:
        if not _named(r.get('interpreted_surname', '')):
            continue
        by_year.setdefault(r['source_date'].strip(), {}).setdefault(labels(r.get('interpreted_surname', '')), 0)
        by_year[r['source_date'].strip()][labels(r.get('interpreted_surname', ''))] += 1
    for year, c in by_year.items():
        out['estate'][year] = _top(c)
        every |= set(c)
    c = {}
    for r in grif:
        if not _named(r.get('surname', '')):
            continue
        lab = labels(r.get('surname', ''))
        c[lab] = c.get(lab, 0) + 1
    out['valuation'] = _top(c)
    every |= set(c)
    for year, people in census.items():
        c = {}
        for p in people:
            if _head(p) and _named(p.get('s', '')):
                lab = labels(p.get('s', ''))
                c[lab] = c.get(lab, 0) + 1
        out['census'][year] = _top(c)
        every |= set(c)
    out['families'] = len({vr.key(x) for x in every})
    return out


def _heads_phrase(forenames):
    """Hugh, two named Patrick and Neil: a forename that repeats is counted, so nobody is listed twice."""
    seen = []
    for f in forenames:
        if f not in [s for s, _ in seen]:
            seen.append((f, forenames.count(f)))
    bits = [f if n == 1 else f'{n_word(n)} named {f}' for f, n in seen]
    return bits[0] if len(bits) == 1 else ', '.join(bits[:-1]) + ' and ' + bits[-1]


def n_word(n):
    words = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
    return words[n] if n < len(words) else str(n)


def households(people):
    """The households of one return, each a list of its rows in the order returned. `h` is a house number, and one
    number can hold more than one census form, each with its own head: those are separate households. A form with
    no head row stays with the first headed form of its house, so a researcher correction that moves a person into
    a household is kept."""
    houses = {}
    for p in people:
        houses.setdefault(p.get('h'), []).append(p)
    out = []
    for rows in houses.values():
        headed = list(dict.fromkeys(p.get('ref') for p in rows if _head(p)))
        if len(headed) < 2:
            out.append(rows)
            continue
        split = {ref: [] for ref in headed}
        for p in rows:
            split[p.get('ref') if p.get('ref') in split else headed[0]].append(p)
        out.extend(split.values())
    return out


def census_facts(fams, census, labels):
    """What each held return says of each family, keeping the quantities apart: {year: {family: {'people',
    'households_headed', 'households_with', 'boarders'}}}. People are everyone with the surname; households headed
    count only heads with the surname; households with are those any of them appears in."""
    out = {}
    for y in sorted(census):
        out[y] = {}
        homes = households(census[y])
        for f in fams:
            spell = labels.spellings_of(f)
            mine = [p for p in census[y] if vr.key(p.get('s', '')) in spell]
            theirs = [h for h in homes if any(vr.key(p.get('s', '')) in spell for p in h)]
            out[y][f] = {'people': len(mine),
                         'households_headed': len([h for h in theirs if any(_head(p) and vr.key(p.get('s', '')) in spell for p in h)]),
                         'households_with': len(theirs),
                         'boarders': len([p for p in mine if str(p.get('r', '')).strip().lower().startswith('boarder')])}
    return out


def coverage(value, fams, facts, where):
    """The census years an authored family caption declares it replaces (the `covers_census_years` column, years
    separated by semicolons; empty means none). Nothing is read from the caption itself. Each year must be a census
    year, listed once, with at least one person of every family the row names in the held return. A bad
    declaration raises ValueError, naming the row. A declaration is the author's assertion that the caption
    replaces the generated beat; it does not show that the caption is accurate."""
    text = (value or '').strip()
    if not text:
        return ()
    years = [y.strip() for y in text.split(';')]
    problems = []
    for y in dict.fromkeys(years):
        if y not in CENSUS_YEARS:
            problems.append(f'{y!r} is not a census year ({", ".join(CENSUS_YEARS)})')
            continue
        if years.count(y) > 1:
            problems.append(f'{y} is listed more than once')
        for f in fams:
            if not facts.get(y, {}).get(f, {}).get('people'):
                problems.append(f'no {y} census evidence for the {f} family')
    if problems:
        raise ValueError(f'{where}: {COVERS} {text!r}: ' + '; '.join(problems))
    return tuple(years)


def _thread(name, i, fams, caption, sort, census, estate, grif, labels, covers=()):
    """One family thread: the census households of the family by year and where it appears. `covers` are the
    census years the user's own family caption declares it replaces; those years get no generated beat. What the
    caption says has no effect."""
    spell = {f: labels.spellings_of(f) for f in fams}
    every = set().union(*spell.values())
    years, sources = [], 0
    for y in sorted({r['source_date'].strip() for r in estate}):
        if any(vr.key(r.get('interpreted_surname', '')) in every for r in estate if r['source_date'].strip() == y):
            years.append(int(y)); sources += 1
    if any(vr.key(r.get('surname', '')) in every for r in grif):
        years.append(1855); sources += 1
    events, houses = [], 0
    fid = f'{name.lower()}:family:{i:02d}'
    for y in sorted(census):
        homes = households(census[y])
        headed = [h for h in homes if any(_head(p) and vr.key(p.get('s', '')) in every for p in h)]
        if not headed:
            continue
        years.append(int(y)); sources += 1; houses += len(headed)
        if y in covers:
            continue        # declared in covers_census_years: the user's own caption replaces this census beat
        groups, houses_in, unclear = [], [], 0
        for f in fams:
            forenames = []
            for home in headed:
                mine = [p for p in home if _head(p) and vr.key(p.get('s', '')) in spell[f]]
                if not mine:
                    continue
                forenames.append(mine[0].get('f', '').strip())
                unclear += len([p for p in home if _head(p)]) > 1
                # everyone on the return, in the order the return lists them, for the names panel
                houses_in.append([{k: m.get(k, '') for k in ('f', 's', 'a', 'r')} for m in home])
            if forenames:
                groups.append((f, forenames))
        events.append(census_event(name, fid, i, y, groups, houses_in, unclear))
    presence = _presence(name, i, fams, years) if years else None
    return {'id': fid, 'label': ' and '.join(fams), 'presence': presence, 'labels': fams, 'start_sort': f'{min(years)}-01-01' if years else sort,
            'span': (max(years) - min(years)) if years else 0, 'sources': sources, 'households': houses,
            'events': events, 'valuation': valuation_event(name, i, fams, every),
            'spellings': sorted(every), 'caption': caption, 'covers': list(covers),
            'census_facts': census_facts(fams, census, labels)}


def threads(base, name):
    """One thread for each told family, in file order. Where the case has a family beats file, its rows are the
    authored families. Every other family the records hold is told by the records alone, and where there is no file every family the
    records hold is a thread, a family being a surname (DECISIONS.md, 2026-11-25 and 2026-11-27).
    {'id', 'label', 'labels', 'start_sort', 'years', 'sources', 'households', 'events'} where `events` are
    the census households of the family, one event for each census year it appears in."""
    beats_file = bt.ASSOC_DIR / (base.name + '_family_beats.csv')
    census, estate, grif = _census(base), _estate_rows(base), _griffiths_rows(base)
    labels = Labels([r.get('interpreted_surname', '') for r in estate] + [p.get('s', '') for y in census for p in census[y]])
    if not beats_file.is_file():
        return auto_threads(name, census, estate, grif, labels)
    out = []
    for i, row in enumerate(_read(beats_file), start=1):
        fams = [f.strip() for f in row['families'].split(';')]
        covers = coverage(row.get(COVERS), fams, census_facts(fams, census, labels), f'{beats_file.name} row {i}')
        out.append(_thread(name, i, fams, row['caption'], row['sort'], census, estate, grif, labels, covers))
    return out + uncovered_threads(name, out, len(_read(beats_file)), census, estate, grif, labels)


def uncovered_threads(name, told, rows, census, estate, grif, labels):
    """The authored family beats are the families the user chose to write. Every other family the records
    hold is still told, by the records alone (`auto`), so the data is surfaced as far as it goes: a surname
    no authored thread stands for gets a thread of its own, numbered after the rows of the family beats file
    so a row added later keeps its number."""
    have = set()
    for t in told:
        have |= set(t.get('spellings', ()))
    extra = []
    for t in auto_threads(name, census, estate, grif, labels):
        if not set(t['spellings']) & have:
            extra.append(t)
    out = []
    for n, t in enumerate(extra, start=rows + 1):
        t = dict(t, id=f'{name.lower()}:family:{n:02d}')
        out.append(_renumber(t, name, n, census, estate, grif, labels))
    return out


def _renumber(t, name, n, census, estate, grif, labels):
    """The same auto thread, rebuilt under its new number so every id inside it agrees."""
    fresh = _thread(name, n, t['labels'], '', '0000-01-01', census, estate, grif, labels)
    fresh['auto'] = True
    return fresh


def auto_threads(name, census, estate, grif, labels):
    """A thread for each family name in the records, in name order. The name is the label of a
    variants row or the spelling as recorded, so spellings group only where the user has agreed them. A
    thread built here has no authored family caption: it is told by the records alone (`auto`)."""
    found = {}
    for r in estate:
        found.setdefault(labels(r.get('interpreted_surname', '')), None)
    for r in grif:
        found.setdefault(labels(r.get('surname', '')), None)
    for y in census:
        for p in census[y]:
            if _head(p):
                found.setdefault(labels(p.get('s', '')), None)
    out = []
    for i, label in enumerate(sorted((x for x in found if _named(x)), key=str.casefold), start=1):
        t = _thread(name, i, [label], '', '0000-01-01', census, estate, grif, labels)
        t['auto'] = True
        out.append(t)
    return out


def register_thread(name, i, label, spellings, years):
    """A family known only from the parish register (its baptisms name the father, a surname no other source
    holds for the townland). Built the same way as the others: a header slide and, in the story, the baptisms."""
    a, z = min(years), max(years)
    thread = {'id': f'{name.lower()}:family:{i:02d}', 'label': label, 'presence': None, 'labels': [label],
              'start_sort': f'{a}-01-01', 'span': z - a, 'sources': 1, 'households': 0, 'events': [],
              'spellings': sorted(spellings), 'auto': True}
    thread['presence'] = _presence(name, i, [label], years)
    return thread


def _presence(name, i, fams, years):
    a, z = min(years), max(years)
    lab = str(a) if a == z else f'{a} to {z}'
    return {'id': f'{name.lower()}:familypresence:{i:02d}', 'type': 'family_presence', 'milestone': False,
            'date': {'kind': 'range', 'label': lab, 'iso': str(a)}, 'sort': f'{a}-01-01',
            'approximate_sort': True, 'title': f'The {" and ".join(fams)} family in the records',
            'text': f'In the records from {lab}.', 'people': [], 'media': [], 'first': a, 'last': z}


def add_register_years(thread, years):
    """The register is a record of the family too: its baptism years widen where the family appears."""
    pe = thread.get('presence')
    if not pe:
        return
    a, z = min([pe['first']] + list(years)), max([pe['last']] + list(years))
    if (a, z) != (pe['first'], pe['last']):
        n = pe['id'].rsplit(':', 1)[1]
        thread['presence'] = _presence(pe['id'].split(':familypresence:')[0], int(n), thread['labels'], [a, z])
        thread['start_sort'] = f'{a}-01-01'
        thread['span'] = z - a


def register_event(name, today, display=None):
    """The parish register as one milestone: how many baptisms and marriages it holds for the townland. A
    townland belongs to one parish, so the first register that holds something for it speaks for it."""
    place_id = bt.case_logainm_id(build.case_dir(name, build.ROOT))
    for key, cfg in bt.REGISTERS.items():
        found = _register_milestone(key, cfg, name, today, display, place_id)
        if found:
            return found
    return None


def _register_milestone(key, cfg, name, today, display, place_id):
    """The milestone for one register. Counts the same rows the baptism events are made from (place stated or
    doubtful, reading published for that register, a day or only a month, 100 years old). A register whose marriage
    entries carry no townland column places none of them here."""
    if not cfg['normalised'].is_file():
        return None
    raw = {r['row_id']: r for r in bt.read_rows(cfg['raw'])} if cfg['raw'].is_file() else {}
    years = []
    for n in bt.read_rows(cfg['normalised']):
        if not bt.at_townland(n, display or name, place_id):
            continue
        if (n.get('townland_status') or '').strip() not in cfg['stated'] + cfg['doubtful']:
            continue
        if (n.get('raw_status') or raw.get(n['row_id'], {}).get('status')) not in cfg['readings']:
            continue
        y = (n.get('date_iso') or '')[:4]
        if y.isdigit() and today.year - int(y) >= bt.BAPTISM_MIN_AGE:
            years.append(int(y))
    marriages, placed, linked, marry_years = 0, False, False, []
    if cfg['marriages'].is_file():
        rows = bt.read_rows(cfg['marriages'])
        if rows and (cfg.get('links') or 'groom_logainm_id' in rows[0]):     # residences on the page, or from linked records
            placed = True
            found = [e for e in bt.marriage_events(display or name, today, place_id)[0] if e['register'] == key]
            placed = bool(found) or not cfg.get('links')
            linked = any('linked' in e for e in found)
            marriages = len(found)
            marry_years = [int(e['sort'][:4]) for e in found]
    if not years and not marry_years:
        return None
    a, z = min(years + marry_years), max(years + marry_years)
    label = str(a) if a == z else f'{a} to {z}'
    text = f'{len(years)} baptisms' + (f' and {marriages} marriages' if placed else '') + f' naming {display or name}, {label}.'
    return {
        'id': f'{name.lower()}:register:{key}', 'type': 'register', 'milestone': False, 'register': key,
        'parish': cfg['parish'], 'cover': cfg['cover'],
        'date': {'kind': 'range', 'label': label, 'iso': str(a)}, 'sort': f'{a}-01-01', 'approximate_sort': True,
        'title': f"The {cfg['parish']} parish register", 'text': text, 'people': [], 'media': [],
        'baptisms': len(years), 'marriages': marriages, 'marriages_placed': placed, 'marriages_linked': linked,
        'association': {'basis': 'page_place', 'label': 'The place is written on the page.'},
        'source': {'label': cfg['label'], 'url': cfg['url'], 'reference': 'baptisms'},
    }


def census_event(name, fid, n, year, groups, households=(), unclear=0):
    """The households of one family in one census year, as an event the story cites. The numbers and the
    forenames of the heads are in `text`, so a caption built from it can be checked against it. `unclear` counts
    the households that return more than one head: no head is then named."""
    parts = []
    for label, forenames in groups:
        count = len(forenames)
        part = f'{count} {label} household' + ('' if count == 1 else 's')
        named = [f for f in forenames if f]
        if len(groups) == 1 and named and not unclear:
            part += ', headed by ' + _heads_phrase(named)
        parts.append(part)
    return {
        'id': f'{name.lower()}:familycensus:{n:02d}:{year}', 'type': 'family_census', 'milestone': False,
        'date': {'kind': 'year', 'label': year, 'iso': year}, 'sort': f'{year}-01-01', 'approximate_sort': True,
        'title': f'The {" and ".join(g[0] for g in groups)} households in {year}',
        'text': ' and '.join(parts) + '.', 'people': [], 'media': [], 'family': fid, 'groups': groups, 'households': [list(h) for h in households],
        'unclear_heads': unclear,
        'association': {'basis': 'census_surname', 'label': CERTAINTY_NOTE},
        'source': {'label': bt.CENSUS_SOURCE + ', ' + year, 'url': build.NAT_ARCHIVES, 'reference': year},
    }


def highlights(found, base):
    """The ids of the families the hub lists first. A file `<slug>_story_highlights.csv` in
    data/research/associations, with a `family` column, is the user's own list and replaces the rule.
    Without it: longest presence, then most sources, then most census households, then name."""
    mine = bt.ASSOC_DIR / (base.name + '_story_highlights.csv')
    if mine.is_file():
        wanted = [r['family'].strip().casefold() for r in _read(mine)]
        picked = [t['id'] for w in wanted for t in found if w in {x.casefold() for x in [t['label']] + t['labels']}]
        if picked:
            return picked
    ranked = sorted(found, key=lambda t: (-t['span'], -t['sources'], -t['households'], t['label'].casefold()))
    return [t['id'] for t in ranked[:HIGHLIGHTS]]
