"""The one place matcher: a place as written to a Logainm townland.

Census attachment, the civil records, the register normalisation and the register checks all use it, so a spelling
agreed once applies to every source. data/reference/place_aliases.csv holds each spelling that is not a townland's
own name. A spelling is discussed with the user before it is added, so every row applies.

    alias       the spelling as written in a source
    logainm_id  the townland it stands for
    townland    that townland's name, for reading
    authority   who agreed it
    basis       why
    added       the date the row was added
    notes       anything else

Matching ignores case, spaces and punctuation. Nothing is guessed, and the written value is never changed.
"""
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACES = ROOT / 'data' / 'processed' / 'places' / 'places.csv'
ALIASES = ROOT / 'data' / 'reference' / 'place_aliases.csv'
FIELDS = ['alias', 'logainm_id', 'townland', 'authority', 'basis', 'added', 'notes']


def key(text):
    return re.sub(r'[^a-z]', '', (text or '').casefold())


def read_csv(path):
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def townlands(path=PLACES):
    """{place key: [(logainm_id, name_en)]} for every Logainm townland held."""
    out = {}
    for r in read_csv(path):
        if r.get('place_type') == 'townland':
            out.setdefault(key(r['name_en']), []).append((r['logainm_id'], r['name_en']))
    return out


def aliases(path=ALIASES):
    """{place key: alias row}."""
    return {key(r['alias']): r for r in read_csv(path)}


def resolve(text, held, alias_rows):
    """(logainm_id, townland, status) for a place as written: exact, alias, ambiguous (the name belongs to more than
    one townland), unmatched, or ('', '', '') when nothing is written."""
    if not (text or '').strip():
        return '', '', ''
    k = key(text)
    hits = held.get(k, [])
    if len(hits) == 1:
        return hits[0][0], hits[0][1], 'exact'
    if len(hits) > 1:
        return '', '', 'ambiguous'
    a = alias_rows.get(k)
    if a:
        return a['logainm_id'], a['townland'], 'alias'
    return '', '', 'unmatched'


def check(path=ALIASES, places=PLACES):
    """Problems with the alias file, as a list of messages. Empty means fine."""
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        header = next(csv.reader(h), [])
    if header != FIELDS:
        return [f'place_aliases.csv header is {header}, expected {FIELDS}']
    held = townlands(places)
    ids = {r['logainm_id'] for r in read_csv(places)}
    errors, seen = [], set()
    for i, r in enumerate(read_csv(path), 2):
        where = f'place_aliases.csv line {i} ({r.get("alias")})'
        k = key(r['alias'])
        if k in seen:
            errors.append(where + ': alias repeats')
        seen.add(k)
        if r['logainm_id'] not in ids:
            errors.append(where + ': logainm_id is not in places.csv')
        if k in held:
            errors.append(where + ': the alias is already the exact name of a townland')
        for field in ('authority', 'basis'):
            if not (r.get(field) or '').strip():
                errors.append(where + ': needs ' + field)
    return errors
