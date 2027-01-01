"""Supporting evidence for the review pages (tools/build_review.py): other records and census households that
bear on a reading. Everything here is worked out from the held files at build time and nothing is stored.

A match is found by name, date and place. It is something to weigh, never proof, and it never changes a
reading. Differences between matched records are shown, because they are often the useful part.

attach(found, root) takes {collection slug: records} and adds to each record an 'evidence' dict:
    summary    one line saying what supports the reading and what differs
    records    list of (what it is, collection slug, record id, detail)
    census     list of text lines
    names      list of text lines on how well each surname is attested
    differs    True when a matched record disagrees on a name
"""
import collections, csv, datetime as dt, glob, re
try:
    from tools import variants_reference as vr, given_names_reference as gn, place_match
except ImportError:
    import variants_reference as vr, given_names_reference as gn, place_match

# Latin forms the registers use, for matching only. Not a reference list and never written to data.
LATIN = {'joannes': 'john', 'joanna': 'johanna', 'jacobus': 'james', 'patricius': 'patrick', 'maria': 'mary',
         'michaelis': 'michael', 'michael': 'michael', 'gulielmus': 'william', 'carolus': 'charles',
         'catharina': 'catherine', 'brigida': 'bridget', 'margarita': 'margaret', 'anna': 'ann',
         'helena': 'ellen', 'eugenius': 'eugene-owen', 'edwardus': 'edward', 'hugo': 'hugh',
         'daniel': 'daniel', 'thomas': 'thomas', 'franciscus': 'francis', 'andreas': 'andrew',
         'dionysius': 'dennis', 'cornelius': 'cornelius', 'rosa': 'rose', 'sara': 'sarah', 'josephus': 'joseph',
         'bernardus': 'bernard', 'petrus': 'peter', 'georgius': 'george', 'elizabetha': 'elizabeth',
         'timotheus': 'timothy', 'mauritius': 'maurice', 'antonius': 'anthony', 'martha': 'martha'}
LIMIT = 4


class Names:
    def __init__(self):
        self.given_groups = gn.groups()
        self.sur = {}
        for r in vr.load():
            for s in r['spellings']:
                self.sur.setdefault(vr.key(s), r['family_id'])

    def given(self, name):
        first = (name or '').split(' ')[0].strip('.,')
        k = gn.key(first)
        if k in LATIN:
            return LATIN[k]
        return self.given_groups.get(k, k) if '[' not in first else ''

    def surname(self, name):
        if '[' in (name or '') or '?' in (name or ''):
            name = re.sub(r'\[.*?\]|\?', '', name)
        k = vr.key(name or '')
        return self.sur.get(k, k)


def split_name(full):
    """(forename, surname, maiden surname) of a civil name as written."""
    full = re.sub(r'\((.*?)\)', '', full or '').strip()
    parts = re.split(r'\s+(?:formerly|late|nee|n\u00e9e)\s+', full, maxsplit=1)
    words = parts[0].split()
    forename = words[0] if words else ''
    surname = words[-1] if len(words) > 1 else ''
    maiden = parts[1].split()[-1] if len(parts) > 1 and parts[1].split() else ''
    return forename, surname, maiden


def number(text):
    m = re.search(r'\d+', str(text or ''))
    return int(m.group()) if m else None


def day(iso):
    try:
        return dt.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- census

def read(path):
    with open(path, encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


class Census:
    """Households of every held census file, indexed by (surname group, forename group) and by townland."""

    def __init__(self, root, names):
        self.names = names
        self.households = collections.defaultdict(list)
        held, aliases = place_match.townlands(), place_match.aliases()
        cache = {}
        for path in sorted(glob.glob(str(root / 'data' / 'source' / 'census' / '*.csv'))):
            year = int(re.search(r'(\d{4})\.csv$', path).group(1))
            for i, r in enumerate(read(path)):
                town = r['townland']
                if town not in cache:
                    cache[town] = place_match.resolve(town, held, aliases)[0]
                new = year == 1926
                house = r['aform_name'] if new else (r['ded'], town, r['house_number'])
                self.households[(year, house)].append({
                    'year': year, 'town': town, 'id': cache[town], 'ded': r['ded'],
                    'forename': r['first_name'] if new else r['firstname'], 'surname': r['surname'],
                    'age': number(r['updated_age'] if new else r['age']),
                    'sex': (r['updated_sex'] if new else r['sex'])[:1].upper(),
                    'house': '' if new else r['house_number'], 'key': (year, house)})
        self.by_person = collections.defaultdict(list)
        self.surnames = collections.defaultdict(lambda: collections.defaultdict(set))
        for key, people in self.households.items():
            for p in people:
                p['s'], p['g'] = names.surname(p['surname']), names.given(p['forename'])
                self.by_person[(p['s'], p['g'])].append(p)
                if p['year'] == 1901:
                    self.surnames[p['s']][(p['id'], p['town'])].add(key)

    def describe(self, person, picked):
        people = ', '.join(f"{p['forename']} {p['surname']} {p['age'] if p['age'] is not None else '?'}" for p in picked)
        house = f", house {person['house']}" if person['house'] else ''
        return f"{person['year']} census, {person['town']} ({person['ded']}){house}: {people}"

    def couple(self, husband, h_surname, wife, year, towns, child='', born=None):
        """Households with this man and woman, at ages that fit a child or marriage in `year`."""
        g, s, w = self.names.given(husband), self.names.surname(h_surname), self.names.given(wife)
        if not (g and s and w and year):
            return []
        found = []
        for man in self.by_person.get((s, g), []):
            if man['sex'] == 'F':
                continue
            house = self.households[man['key']]
            for woman in house:
                if woman['g'] != w or woman['sex'] == 'M' or woman['s'] != s or woman['age'] is None:
                    continue
                if not 15 <= woman['age'] - (man['year'] - year) <= 50:
                    continue
                kids = [p for p in house if child and born and p['g'] == self.names.given(child) and p['s'] == s
                        and p['age'] is not None and abs((p['year'] - born) - p['age']) <= 3]
                same = man['id'] and man['id'] in towns
                note = ('child of that name and fitting age present' if kids else '')
                here = 'same townland' if same else ('different townland' if towns else 'townland not written in the record')
                found.append(((not kids, not same, man['year']),
                              self.describe(man, [man, woman] + kids) + '. ' + '; '.join(v for v in (here, note) if v) + '.'))
        found.sort()
        lines = [text for _, text in found[:LIMIT]]
        if len(found) > LIMIT:
            lines.append(f'{len(found) - LIMIT} further households also fit these names, so they do not single one out.')
        return lines

    def person(self, forename, surname, birth_year, towns):
        g, s = self.names.given(forename), self.names.surname(surname)
        if not (g and s and birth_year):
            return []
        found = [((not (p['id'] and p['id'] in towns), p['year']),
                  self.describe(p, [p]) + ('. same townland.' if p['id'] in towns and p['id'] else '.'))
                 for p in self.by_person.get((s, g), [])
                 if p['age'] is not None and abs((p['year'] - birth_year) - p['age']) <= 5]
        found.sort()
        if towns and found and found[0][0][0] is False:
            found = [f for f in found if not f[0][0]]
        return [t for _, t in found[:LIMIT]]

    def attested(self, surname, towns):
        """How well a surname is attested in the 1901 files held, in the record's townland and overall."""
        s = self.names.surname(surname)
        if not s:
            return ''
        places = self.surnames.get(s, {})
        total = sum(len(v) for v in places.values())
        if not total:
            return f'{surname}: no household of this surname or a recorded variant in the 1901 returns held.'
        here = [(len(v), town) for (i, town), v in places.items() if i and i in towns]
        top = sorted(((len(v), town) for (_, town), v in places.items()), reverse=True)[:3]
        text = f'{surname}: {total} households in the 1901 returns held'
        if here:
            text += ', including ' + ', '.join(f'{n} in {t}' for n, t in here)
        elif towns:
            text += ', none in the townland given'
        return text + '. Most in ' + ', '.join(f'{t} ({n})' for n, t in top) + '.'


# ---------------------------------------------------------------- records against records

def couple_key(names, w):
    key = (names.given(w.get('father', '')), names.surname(w.get('fsur', '')), names.given(w.get('mother', '')))
    return key if all(key) else None


def wedding_key(names, w):
    key = (names.given(w.get('groom', '')), names.surname(w.get('gsur', '')), names.given(w.get('bride', '')))
    return key if all(key) else None


def compare(names, a, b, fields):
    agree, differ = [], []
    for label, field, kind in fields:
        x, y = a.get(field, ''), b.get(field, '')
        if not x or not y:
            continue
        f = names.given if kind == 'g' else names.surname
        (agree.append(label) if f(x) == f(y) else differ.append(f'{label}: {x} here, {y} there'))
    ta, tb = a.get('towns') or {}, b.get('towns') or {}
    if ta and tb:
        (agree.append('townland') if set(ta) & set(tb) else
         differ.append(f"townland: {', '.join(ta.values())} here, {', '.join(tb.values())} there"))
    da, db = day(a.get('date')), day(b.get('date'))
    if da and db and abs((da - db).days) <= 45:
        agree.append('date' if da == db else f'date within {abs((da - db).days)} days')
    return agree, differ


CHILD = (('child', 'child', 'g'), ('father', 'father', 'g'), ('father surname', 'fsur', 's'),
         ('mother', 'mother', 'g'), ("mother's maiden surname", 'msur', 's'))
WEDDING = (('groom', 'groom', 'g'), ('groom surname', 'gsur', 's'), ('bride', 'bride', 'g'), ('bride surname', 'bsur', 's'))


def detail(agree, differ, when):
    parts = [when] if when else []
    if any(d.startswith("mother's maiden surname") for d in differ):
        parts.append('May be a different couple')
    if agree:
        parts.append('Agrees on ' + ', '.join(agree))
    if differ:
        parts.append('DIFFERS on ' + '; '.join(differ))
    return '. '.join(parts)


def attach(found, root):
    names = Names()
    census = Census(root, names)
    births, weddings = [], []
    for slug, records in found.items():
        for r in records:
            kind = r['who'].get('kind')
            if kind in ('baptism', 'birth'):
                births.append((slug, r))
            elif kind == 'marriage':
                weddings.append((slug, r))
    by_couple, by_child, by_wedding, by_groom = (collections.defaultdict(list) for _ in range(4))
    for slug, r in births:
        w = r['who']
        if couple_key(names, w):
            by_couple[couple_key(names, w)].append((slug, r))
        if w.get('child') and w.get('year'):
            by_child[(names.given(w['child']), w['year'])].append((slug, r))
    for slug, r in weddings:
        w = r['who']
        if wedding_key(names, w):
            by_wedding[wedding_key(names, w)].append((slug, r))
        by_groom[(names.given(w.get('bride', '')), w.get('year'))].append((slug, r))

    def label(slug):
        return slug.replace('-', ' ').rstrip('s')

    for slug, records in found.items():
        for r in records:
            w = r['who']
            kind, year, towns = w.get('kind'), w.get('year'), w.get('towns') or {}
            matches, lines, differs, seen = [], [], False, {r['id']}

            def add(what, other_slug, other, fields, conflicts=True):
                nonlocal differs
                if other['id'] in seen:
                    return
                seen.add(other['id'])
                agree, differ = compare(names, w, other['who'], fields)
                differs = differs or (conflicts and any(not d.startswith('townland') for d in differ))
                matches.append((what, other_slug, other['id'],
                                detail(agree, differ, other['who'].get('date') or str(other['who'].get('year') or ''))))

            if kind in ('baptism', 'birth'):
                mine = couple_key(names, w)
                # the same birth in another register
                near = by_couple.get(mine, []) + [x for y in ((year - 1, year, year + 1) if year else ())
                                                  for x in by_child.get((names.given(w.get('child', '')), y), [])]
                for s, o in near:
                    v = o['who']
                    if s == slug or v['kind'] == kind:
                        continue
                    gap = (day(w.get('date')), day(v.get('date')))
                    close = all(gap) and abs((gap[0] - gap[1]).days) <= 45
                    same_child = names.given(w.get('child', '')) == names.given(v.get('child', ''))
                    shared = sum(bool(w.get(f)) and bool(v.get(f)) and fn(w[f]) == fn(v[f]) for f, fn in
                                 (('father', names.given), ('fsur', names.surname), ('mother', names.given),
                                  ('msur', names.surname)))
                    if same_child and close and shared >= 2:
                        add(f'Same birth, {label(s)}', s, o, CHILD)
                siblings = [(s, o) for s, o in by_couple.get(mine, [])
                            if year and o['who'].get('year') and abs(o['who']['year'] - year) <= 20]
                siblings.sort(key=lambda x: abs(x[1]['who']['year'] - year))
                count = 0
                for s, o in siblings:
                    if o['id'] not in seen and count < LIMIT:
                        add(f'Same parents\' forenames and surname, {label(s)}', s, o, CHILD[1:])
                        count += 1
                if mine:
                    for s, o in by_wedding.get(mine, []):
                        if year and o['who'].get('year') and 0 <= year - o['who']['year'] <= 25:
                            add(f"Parents' marriage, {label(s)}", s, o,
                                (('father surname', 'x', 's'),))
                            seen_ms, theirs = w.get('msur'), o['who'].get('bsur')
                            if seen_ms and theirs:
                                same = names.surname(seen_ms) == names.surname(theirs)
                                last = matches[-1]
                                matches[-1] = last[:3] + (last[3] + '. ' + (
                                    "Agrees on mother's maiden surname" if same else
                                    f"DIFFERS on mother's maiden surname: {seen_ms} here, {theirs} there. May be a different couple"),)
                                differs = differs or not same
                lines = census.couple(w.get('father'), w.get('fsur'), w.get('mother'), year, towns,
                                      w.get('child'), year)
            elif kind == 'marriage':
                mine = wedding_key(names, w)
                same_day = by_wedding.get(mine, []) + by_groom.get((names.given(w.get('bride', '')), year), [])
                for s, o in same_day:
                    v = o['who']
                    gap = (day(w.get('date')), day(v.get('date')))
                    close = all(gap) and abs((gap[0] - gap[1]).days) <= 45
                    shared = sum(bool(w.get(f)) and bool(v.get(f)) and fn(w[f]) == fn(v[f]) for f, fn in
                                 (('groom', names.given), ('gsur', names.surname), ('bride', names.given),
                                  ('bsur', names.surname)))
                    if s != slug and close and shared >= 3:
                        add(f'Same marriage, {label(s)}', s, o, WEDDING)
                children = [(s, o) for s, o in by_couple.get(mine, [])
                            if year and o['who'].get('year') and 0 <= o['who']['year'] - year <= 25]
                children.sort(key=lambda x: x[1]['who']['year'])
                for s, o in children[:LIMIT + 2]:
                    wife, theirs = w.get('bsur'), o['who'].get('msur')
                    add(f'Child of a couple with these names, {label(s)}', s, o, ())
                    if wife and theirs:
                        same = names.surname(wife) == names.surname(theirs)
                        last = matches[-1]
                        matches[-1] = last[:3] + (last[3] + '. ' + ("Agrees on bride's surname" if same else
                                      f"DIFFERS on bride's surname: {wife} here, {theirs} there. May be a different couple"),)
                        differs = differs or not same
                lines = census.couple(w.get('groom'), w.get('gsur'), w.get('bride'), year, towns)
            elif kind == 'death' and year and w.get('age') is not None:
                lines = census.person(w.get('forename'), w.get('surname'), year - w['age'], towns)

            attested, done = [], set()
            for surname in (w.get('fsur'), w.get('msur'), w.get('gsur'), w.get('bsur'), w.get('surname')):
                if surname and names.surname(surname) not in done:
                    done.add(names.surname(surname))
                    text = census.attested(surname, towns)
                    if text:
                        attested.append(text)
            support = []
            if matches:
                support.append(f'{len(matches)} related record{"s" if len(matches) > 1 else ""}')
            if lines:
                support.append('a fitting census entry')
            summary = ('Found ' + ' and '.join(support) + '.') if support else 'No related record or census entry found by name.'
            if differs:
                summary += ' At least one detail differs.'
            r['evidence'] = {'summary': summary, 'records': matches, 'census': lines, 'names': attested,
                             'differs': differs, 'supported': bool(support)}
