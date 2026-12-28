"""Shared surname-variant reference (DECISIONS.md, 2026-11-05).

data/reference/surname_variants.csv holds spelling families as they are captured, because
variants recur across records and geography. One row is one family:

    family_id    short slug, unique
    label        the name a family plate would carry. A handle, not a correction
    spellings    the spellings as recorded, separated by |  (at least two)
    authority    who confirmed it
    basis        why
    observed_in  where it was seen
    added        the date the row was added
    notes        anything else

This file is the single surname dictionary (DECISIONS.md, 2026-11-06). A variant is discussed with the user before
it is added, so every row applies to every townland: the build gives each page the families whose spellings it
holds. An assistant never adds a row without that agreement. A spelling may sit in only one family.
Matching ignores case, spaces and punctuation."""
import csv
import functools
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / 'data' / 'reference' / 'surname_variants.csv'
FIELDS = ['family_id', 'label', 'spellings', 'authority', 'basis', 'observed_in', 'added', 'notes']


@functools.lru_cache(maxsize=None)      # pure, and called hundreds of thousands of times in a check
def key(spelling):
    """A comparison key for a surname: lower case letters only, with the Irish prefix written one way.

    Mac, Mc, M' and a separate M ("M Kee") are one prefix, so MacGinty, McGinty, M'Ginty and M Ginty share a key.
    Mac is folded only before three or more letters, so Mack and Mace stay as they are."""
    text = str(spelling).strip()
    text = re.sub(r"^M['\u2018\u2019`\u00b4]\s*|^M\s+(?=[A-Za-z])", 'Mc', text)
    k = re.sub(r'[^a-z]', '', text.casefold())
    return re.sub(r'^mac(?=[a-z]{3})', 'mc', k)


def load(path=PATH):
    """Rows as dicts, with spellings as a list. An absent file is an empty reference."""
    if not pathlib.Path(path).is_file():
        return []
    with open(path, encoding='utf-8-sig', newline='') as h:
        rows = list(csv.DictReader(h))
    for r in rows:
        r['spellings'] = [s.strip() for s in (r.get('spellings') or '').split('|') if s.strip()]
    return rows


def check(path=PATH):
    """Problems with the reference file, as a list of messages. Empty means fine."""
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with open(path, encoding='utf-8-sig', newline='') as h:
        header = next(csv.reader(h), [])
    if header != FIELDS:
        return ['surname_variants.csv header is %s, expected %s' % (header, FIELDS)]
    errors, seen = [], set()
    for i, r in enumerate(load(path), 2):
        where = 'surname_variants.csv line %d (%s)' % (i, r.get('family_id') or '?')
        fid = r.get('family_id', '')
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', fid):
            errors.append(where + ': family_id must be a lower case slug')
        if fid in seen:
            errors.append(where + ': family_id repeats')
        seen.add(fid)
        if len({key(s) for s in r['spellings']}) < 2:
            errors.append(where + ': needs at least two different spellings')
        if key(r['label']) not in {key(s) for s in r['spellings']}:
            errors.append(where + ': label must be one of the spellings')
        for f in ('authority', 'basis', 'observed_in'):
            if not r.get(f, '').strip():
                errors.append(where + ': needs ' + f)
    errors += overlaps(load(path))
    return errors


def overlaps(rows):
    """A message for each spelling held by more than one family."""
    holders = {}
    for r in rows:
        for k in {key(sp) for sp in r['spellings']}:
            holders.setdefault(k, []).append(r['family_id'])
    return ['surname_variants.csv: the spelling %s is in more than one family (%s)' % (k, ', '.join(ids))
            for k, ids in sorted(holders.items()) if len(ids) > 1]


def page_families(present, rows=None):
    """Families for a page: label and spellings, for families with a spelling in `present`
    (an iterable of surnames the case holds)."""
    rows = load() if rows is None else rows
    have = {key(x) for x in present}
    return [{'label': r['label'], 'recorded_as': list(r['spellings'])} for r in rows
            if have & {key(sp) for sp in r['spellings']}]


def lookup(spelling, rows=None):
    """Families that list this spelling."""
    rows = load() if rows is None else rows
    k = key(spelling)
    return [r for r in rows if k in {key(s) for s in r['spellings']}]
